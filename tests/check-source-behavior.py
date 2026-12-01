#!/usr/bin/env python3
"""Check retained Excel-to-EAD behavior with synthetic SpreadsheetML and Saxon-HE."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

PROJECT = Path(__file__).resolve().parents[1]
STYLESHEET = PROJECT / 'src/Excel-to-DSC.xsl'
SS = 'urn:schemas-microsoft-com:office:spreadsheet'
EAD = {'e': 'urn:isbn:1-931666-22-9'}
NAMED = {5:'date_expression',6:'year_begin',7:'month_begin',8:'day_begin',9:'year_end',10:'month_end',11:'day_end',12:'bulk_year_begin',13:'bulk_month_begin',14:'bulk_day_begin',15:'bulk_year_end',16:'bulk_month_end',17:'bulk_day_end',18:'instance_type',19:'container_1_type',20:'container_profile',21:'barcode',23:'container_2_type',25:'container_3_type',27:'extent_number',28:'extent_value',29:'generic_extent',53:'component_id',54:'system_id'}

def spreadsheet(rows, target):
    book = ET.Element(f'{{{SS}}}Workbook')
    sheet = ET.SubElement(book, f'{{{SS}}}Worksheet', {f'{{{SS}}}Name':'ContainerList'})
    table = ET.SubElement(sheet, f'{{{SS}}}Table')
    for values in [{1:'Level number'}, *rows]:
        row = ET.SubElement(table, f'{{{SS}}}Row')
        for col in range(1,57):
            cell = ET.SubElement(row, f'{{{SS}}}Cell')
            if col in NAMED:
                ET.SubElement(cell, f'{{{SS}}}NamedCell', {f'{{{SS}}}Name':NAMED[col]})
            if col in values:
                ET.SubElement(cell, f'{{{SS}}}Data', {f'{{{SS}}}Type':'String'}).text = str(values[col])
    ET.ElementTree(book).write(target, encoding='utf-8', xml_declaration=True)

def run(classpath, rows, work, expected_failure=False):
    source, output = work/'sheet.xml', work/'ead.xml'
    spreadsheet(rows, source)
    result = subprocess.run(['java','-cp',classpath,'net.sf.saxon.Transform','-s:'+str(source),'-xsl:'+str(STYLESHEET),'-o:'+str(output)],capture_output=True,text=True,timeout=60)
    if expected_failure:
        assert result.returncode != 0 and 'jumping from 1 to 3' in result.stderr, result.stderr
        return
    assert result.returncode == 0, result.stderr
    return ET.parse(output)

def row(depth,title,box=None,folder=None,level='file',date='1970'):
    values={1:depth,2:level,4:title,5:date}
    if box is not None: values[22]=box
    if folder is not None: values[24]=folder
    return values

def check(classpath):
    passed=[]
    with tempfile.TemporaryDirectory() as directory:
        work=Path(directory)
        doc=run(classpath,[row(1,'Parent','13',level='series'),row(2,'Child','13','2-4')],work)
        parent=doc.find('.//e:dsc/e:c',EAD);child=parent.find('e:c',EAD)
        assert parent.findtext('e:did/e:container',namespaces=EAD)=='13'
        assert [x.text for x in child.findall('e:did/e:container',EAD)]==['13','2-4']
        passed.append('A parent and its child each retain their own container values.')
        barcode = '39002000000001'
        barcode_row = row(1, 'Barcode probe', '1', '1')
        barcode_row[21] = barcode
        barcode_doc = run(classpath, [barcode_row], work)
        top_container = barcode_doc.find('.//e:dsc/e:c/e:did/e:container', EAD)
        assert top_container is not None and top_container.get('label') == f'mixed_materials ({barcode})'
        passed.append('The generated top-container label includes the source barcode.')
        assert doc.findtext('.//e:archdesc/e:did/e:unittitle',namespaces=EAD)=='collection title'
        assert doc.findtext('.//e:archdesc/e:did/e:unitdate',namespaces=EAD)=='undated'
        passed.append('The generated collection wrapper uses the documented placeholders.')
        for value in ['1-10b','5-1','11 (Oversize)']:
            doc=run(classpath,[row(1,'Indicator probe',value)],work)
            assert doc.findtext('.//e:dsc/e:c/e:did/e:container',namespaces=EAD)==value
            passed.append('Container indicator retained: '+value)
        doc=run(classpath,[row(2,'Omitted first'),row(2,'Omitted second'),row(1,'Root'),row(2,'Child')],work)
        assert [e.text for e in doc.findall('.//e:dsc//e:unittitle',EAD)]==['Root','Child']
        passed.append('Rows before the first depth-1 component are omitted.')
        run(classpath,[row(1,'Root'),row(3,'Jump')],work,expected_failure=True)
        passed.append('A jump from depth 1 to 3 terminates with the affected row.')
        doc=run(classpath,[row(1,'Series typo',level='Series')],work)
        assert doc.find('.//e:dsc/e:c',EAD).get('level')=='file'
        passed.append('Unrecognized level capitalization defaults to file.')
        doc=run(classpath,[row(1,'Dates',date='1970'),{1:0,5:'1980'},row(2,'Child',date='1990')],work)
        assert [e.text for e in doc.findall('.//e:dsc/e:c/e:did/e:unitdate',EAD)]==['1970','1980']
        passed.append('A depth-0 row adds a date to the preceding component.')
    return {'checked_on':date.today().isoformat(),'source':str(STYLESHEET.relative_to(PROJECT)),'sha256':hashlib.sha256(STYLESHEET.read_bytes()).hexdigest(),'processor':'Java / supplied Saxon classpath','scope':'Synthetic SpreadsheetML transformed by the retained stylesheet; no Excel export, remote project execution or ArchivesSpace import.','checks':passed}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--saxon-classpath',required=True)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=check(args.saxon_classpath)
    text=json.dumps(result,indent=2)+'\n'
    if args.output:args.output.write_text(text)
    print(text,end='')
