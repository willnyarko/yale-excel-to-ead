# Yale Excel-to-EAD

This folder holds the Excel-to-EAD workflow that staff at Yale use in production to turn a container list in Excel into EAD for ArchivesSpace. It is the Yale Custom 1.0 workflow: the [Yale Excel workbook](spreadsheet/excel-to-dsc-Yale-Template.xlsx), the [March 2021 oXygen project](oxygen/aspace-plus-excel-at-yale-2021-03-30.xpr), and the [workbook guide](guides/ASpaceExcelGuide.docx), which describes how staff enter archival description.

Work in a copy of the workbook, and keep the `ContainerList` sheet, its hidden columns and its named cells as they are, because the transformation depends on them. Save the working copy as **XML Spreadsheet 2003**. Open the project in oXygen XML Editor, run the scenario named **3 Excel-to-EAD** on that XML file, and inspect the hierarchy, dates and containers it produces. Then use **4 prep-EAD-for-ASpace** and the validation scenario **PreIngest-validation** to prepare the EAD for review before import.

The oXygen project retrieves its stylesheets and schemas over the network, from the URLs preserved in the project file. The [FOP configuration](oxygen/fop-preview.xconf) supports PDF preview. For maintainers, the [local copy of Excel-to-DSC.xsl](src/Excel-to-DSC.xsl), from the version this workflow uses, makes it possible to test the transformation against that version, whatever changes are made upstream later.

The tests build small sample workbooks in SpreadsheetML and check the EAD the transformation produces. To run them, install Java, Saxon-HE and its resolver libraries, then run this from the `yale-excel-to-ead` folder:

```sh
python3 tests/check-source-behavior.py --saxon-classpath '/path/to/saxon/*'
```

The workbook and guide came from [Yale's workflow guide](https://guides.library.yale.edu/c.php?g=296249&p=4694565). The transformation and the workbook source are maintained in [Excel-to-DSC](https://github.com/fordmadox/Excel-to-DSC).
