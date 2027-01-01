"""
A port of the wxWidgets grid sample (samples/grid/griddemo.cpp) to wxPython.

It shows most of the features of wx.grid.Grid: cell attributes, renderers and
editors (built-in and custom ones), custom column headers, selection, freezing,
rendering to a bitmap, all the grid events and, with the "table test" commands
in the File menu, grids using their own table classes.

The C++ sample was written by Michael Bedward, Julian Smart and Vadim Zeitlin.
"""

from dataclasses import dataclass

import wx
import wx.adv
import wx.grid

# wxPython 4.4.0 doesn't have the binders for these two events yet
EVT_GRID_ROW_LABEL_SIZE = (getattr(wx.grid, "EVT_GRID_ROW_LABEL_SIZE", None) or
                           wx.PyEventBinder(wx.grid.wxEVT_GRID_ROW_LABEL_SIZE))
EVT_GRID_COL_LABEL_SIZE = (getattr(wx.grid, "EVT_GRID_COL_LABEL_SIZE", None) or
                           wx.PyEventBinder(wx.grid.wxEVT_GRID_COL_LABEL_SIZE))

# wxPython 4.4.0 doesn't have the options for the overlay selection yet
HAS_OVERLAY_OPTIONS = hasattr(wx.grid, "GridOverlayOptions")

SAMPLE_XPM = [
    b"32 32 10 1",
    b"  c None",
    b". c #2020FF",
    b"+ c #8080FF",
    b"@ c #C0C0FF",
    b"# c #FFFF00",
    b"$ c #FFFF80",
    b"% c #FF2020",
    b"& c #FF4848",
    b"* c #FFFFDF",
    b"= c #FFC0C0",
    b"                                ",
    b"                                ",
    b"                                ",
    b"                                ",
    b"                                ",
    b"        ..............          ",
    b"        .++++++++++++.          ",
    b"        .++++++++++++.          ",
    b"        .+@@+++++++++.          ",
    b"        .+@@+++++++++.          ",
    b"        .+@@+++++++++.          ",
    b"        .+@@++++++##############",
    b"        .+@@++++++#$$$$$$$$$$$$#",
    b"%%%%%%%%.+@@++++++#$$$$$$$$$$$$#",
    b"%&&&&&&&.+@@++++++#$**$$$$$$$$$#",
    b"%&&&&&&&.+@@++++++#$**$$$$$$$$$#",
    b"%&==&&&&.+++++++++#$**$$$$$$$$$#",
    b"%&==&&&&.+++++++++#$**$$$$$$$$$#",
    b"%&==&&&&..........#$**$$$$$$$$$#",
    b"%&==&&&&&&&&&%    #$**$$$$$$$$$#",
    b"%&==&&&&&&&&&%    #$**$$$$$$$$$#",
    b"%&==&&&&&&&&&%    #$**$$$$$$$$$#",
    b"%&==&&&&&&&&&%    #$$$$$$$$$$$$#",
    b"%&==&&&&&&&&&%    #$$$$$$$$$$$$#",
    b"%&&&&&&&&&&&&%    ##############",
    b"%&&&&&&&&&&&&%                  ",
    b"%%%%%%%%%%%%%%                  ",
    b"                                ",
    b"                                ",
    b"                                ",
    b"                                ",
    b"                                ",
]

#---------------------------------------------------------------------------
# Custom column headers

class CustomColumnHeaderRenderer(wx.grid.GridColumnHeaderRenderer):
    """Renders column header cells without borders and in italic."""

    def __init__(self, colFg, colBg):
        super().__init__()
        self.colFg = colFg
        self.colBg = colBg

    def DrawLabel(self, grid, dc, value, rect, horizAlign, vertAlign,
                  textOrientation):
        dc.SetTextForeground(self.colFg)
        dc.SetFont(wx.ITALIC_FONT.Bold())
        dc.DrawLabel(value, rect, horizAlign | vertAlign)

    def DrawBorder(self, grid, dc, rect):
        dc.SetPen(wx.TRANSPARENT_PEN)
        dc.SetBrush(wx.Brush(self.colBg))
        dc.DrawRectangle(rect)

    def DrawHighlighted(self, grid, dc, rect, rowOrCol, flags=0):
        dc.SetPen(wx.TRANSPARENT_PEN)
        dc.SetBrush(wx.Brush(wx.Colour(240, 20, 15, 180)))
        dc.DrawRectangle(rect)


class CustomColumnHeadersProvider(wx.grid.GridCellAttrProvider):
    """
    Attribute provider using the custom column header renderer above. It isn't
    used by default, call UseCustomColHeaders() to enable it.
    """

    def __init__(self):
        super().__init__()
        # The grid only borrows the renderers, so keep them here
        self.customOddRenderer = CustomColumnHeaderRenderer(wx.YELLOW, wx.BLUE)
        self.customEvenRenderer = CustomColumnHeaderRenderer(wx.WHITE, wx.BLACK)
        self.useCustom = False

    def UseCustomColHeaders(self, use=True):
        self.useCustom = use

    def GetColumnHeaderRenderer(self, col):
        if self.useCustom:
            # Use different renderers for odd and even columns, just to show
            # that it is possible
            return self.customOddRenderer if col % 2 else self.customEvenRenderer
        return super().GetColumnHeaderRenderer(col)


#---------------------------------------------------------------------------
# Custom renderer and editor showing stars as used for rating

MAX_STARS = 5

def GetStarValue(grid, row, col):
    """Return the cell value as a number between 0 and MAX_STARS."""
    try:
        value = int(grid.GetCellValue(row, col))
    except ValueError:
        return 0
    return value if 0 <= value <= MAX_STARS else 0


def GetStarString(numBlackStars):
    return "\u2605" * numBlackStars + "\u2606" * (MAX_STARS - numBlackStars)


class MyGridStarRenderer(wx.grid.GridCellRenderer):
    """Renders a number as black stars, followed by white ones up to 5 stars."""

    def Draw(self, grid, attr, dc, rect, row, col, isSelected):
        super().Draw(grid, attr, dc, rect, row, col, isSelected)

        # SetTextColoursAndFont() of the C++ class is not available in Python
        dc.SetBackgroundMode(wx.BRUSHSTYLE_TRANSPARENT)
        if not grid.IsThisEnabled():
            dc.SetTextForeground(wx.SystemSettings.GetColour(wx.SYS_COLOUR_GRAYTEXT))
        elif isSelected and not grid.UsesOverlaySelection():
            dc.SetTextForeground(grid.GetSelectionForeground())
        else:
            dc.SetTextForeground(attr.GetTextColour())
        dc.SetFont(attr.GetFont())

        grid.DrawTextRectangle(dc, GetStarString(GetStarValue(grid, row, col)),
                               rect, attr)

    def GetBestSize(self, grid, attr, dc, row, col):
        dc.SetFont(attr.GetFont())
        return dc.GetTextExtent(GetStarString(MAX_STARS))

    def Clone(self):
        return MyGridStarRenderer()


class MyGridStarEditor(wx.grid.GridCellActivatableEditor):
    """Activatable editor cycling the number of stars on each activation."""

    def __init__(self):
        super().__init__()
        self.value = ""

    def TryActivate(self, row, col, grid, actSource):
        origin = actSource.GetOrigin()
        numStars = None

        if origin == wx.grid.GridActivationSource.Program:
            # It isn't really possible to programmatically start editing a
            # cell using this editor.
            return wx.grid.GridActivationResult.DoNothing()

        if origin == wx.grid.GridActivationSource.Key:
            key = actSource.GetKeyEvent().GetKeyCode()
            if ord("0") <= key <= ord("5"):
                numStars = key - ord("0")
            elif key != wx.WXK_SPACE:     # space cycles over the values
                return wx.grid.GridActivationResult.DoNothing()

        # Ideally we should use the mouse event position to determine on which
        # star the user clicked, but for now keep it simple and just cycle
        # through the star values for mouse events, too.
        if numStars is None:
            numStars = (GetStarValue(grid, row, col) + 1) % (MAX_STARS + 1)

        self.value = str(numStars)
        return wx.grid.GridActivationResult.DoChange(self.value)

    def DoActivate(self, row, col, grid):
        grid.SetCellValue(row, col, self.value)

    def Clone(self):
        return MyGridStarEditor()


class MyGridCellRenderer(wx.grid.GridCellStringRenderer):
    """
    Do something that the default renderer doesn't do, just to show that it is
    possible to alter the appearance of the cell beyond what the attributes
    allow.
    """

    def Draw(self, grid, attr, dc, rect, row, col, isSelected):
        super().Draw(grid, attr, dc, rect, row, col, isSelected)

        dc.SetPen(wx.GREEN_PEN)
        dc.SetBrush(wx.TRANSPARENT_BRUSH)
        dc.DrawEllipse(rect)

    def Clone(self):
        return MyGridCellRenderer()


#---------------------------------------------------------------------------
# The main window

class GridFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="wxWidgets grid class demo")
        icon = wx.Icon()
        icon.CopyFromBitmap(wx.Bitmap(SAMPLE_XPM))
        self.SetIcon(icon)

        # Add the cells to the selection when using the select menu?
        self.addToSel = False
        self.sizeGrid = 10000       # last size used for the virtual table
        self.gridBitmap = None      # shown by the "Render" window

        self.grid = wx.grid.Grid(self, pos=(0, 0), size=self.FromDIP(wx.Size(800, 450)))
        self.logWin = wx.TextCtrl(self, size=(-1, 8*self.GetCharHeight()),
                                  style=wx.TE_MULTILINE)
        self.logOld = wx.Log.SetActiveTarget(wx.LogTextCtrl(self.logWin))
        wx.Log.DisableTimestamp()
        self.Bind(wx.EVT_WINDOW_DESTROY, self.OnDestroy, self)

        self.CreateMenus()
        self.BindGridEvents()
        self.InitGrid()

        topSizer = wx.BoxSizer(wx.VERTICAL)
        topSizer.Add(self.grid, wx.SizerFlags(2).Expand())
        topSizer.Add(self.logWin, wx.SizerFlags(1).Expand())
        self.SetSizerAndFit(topSizer)

        self.Centre()

    #-----------------------------------------------------------------------
    # Menus

    def AddItem(self, menu, text, handler=None, help="", kind=wx.ITEM_NORMAL,
                checked=False, id=wx.ID_ANY):
        """Append an item to the menu and bind its handler."""
        item = menu.Append(id, text, help, kind)
        if checked:
            item.Check()
        if handler:
            self.Bind(wx.EVT_MENU, handler, item)
        return item

    def AddCheckItem(self, menu, text, handler=None, checked=False, help=""):
        return self.AddItem(menu, text, handler, help, wx.ITEM_CHECK, checked)

    def AddRadioItem(self, menu, text, handler):
        return self.AddItem(menu, text, handler, kind=wx.ITEM_RADIO)

    def CreateMenus(self):
        menuBar = wx.MenuBar()
        menuBar.Append(self.CreateFileMenu(), "&File")
        menuBar.Append(self.CreateViewMenu(), "&Grid")
        menuBar.Append(self.CreateColourMenu(), "&Colours")
        menuBar.Append(self.CreateEditMenu(), "&Edit")
        menuBar.Append(self.CreateSelectMenu(), "&Select")
        menuBar.Append(self.CreateAutosizeMenu(), "&Autosize")

        helpMenu = wx.Menu()
        self.AddItem(helpMenu, "&About wxGrid demo", self.OnAbout, id=wx.ID_ABOUT)
        menuBar.Append(helpMenu, "&Help")

        self.SetMenuBar(menuBar)

    def CreateFileMenu(self):
        menu = wx.Menu()
        self.AddItem(menu, "&Virtual table test\tCtrl-V", self.OnVTable)
        self.AddItem(menu, "&Bugs table test\tCtrl-B", self.OnBugsTable)
        self.AddItem(menu, "&Tabular table test\tCtrl-T", self.OnTabularTable)
        menu.AppendSeparator()

        setup = wx.Menu()
        self.renderRowLabels = self.AddCheckItem(setup, "Render row labels", checked=True)
        self.renderColLabels = self.AddCheckItem(setup, "Render column labels", checked=True)
        self.renderGridLines = self.AddCheckItem(setup, "Render grid cell lines", checked=True)
        self.renderBorder = self.AddCheckItem(setup, "Render border", checked=True)
        self.renderSelection = self.AddCheckItem(setup, "Render selection highlight")
        setup.AppendSeparator()
        self.renderLometric = self.AddCheckItem(setup, "Use LOMETRIC mapping mode")
        self.renderDefaultSize = self.AddCheckItem(setup, "Use wxDefaultSize")
        self.renderMargin = self.AddCheckItem(setup, "Logical 50 unit margin")
        self.renderZoom = self.AddCheckItem(setup, "Zoom 125%")
        menu.AppendSubMenu(setup, "Render setup")

        self.AddItem(menu, "Render", self.OnGridRender, id=wx.ID_PRINT)
        self.AddItem(menu, "Render G5:P30", self.OnGridRenderCoords)
        menu.AppendSeparator()
        self.AddItem(menu, "Clear &log\tCtrl-L", self.OnClear, id=wx.ID_CLEAR)
        menu.AppendSeparator()
        self.AddItem(menu, "E&xit\tAlt-X", self.OnQuit, id=wx.ID_EXIT)
        return menu

    def CreateViewMenu(self):
        menu = wx.Menu()
        self.AddCheckItem(menu, "&Row labels", self.OnToggleRowLabels, True)
        self.AddCheckItem(menu, "&Col labels", self.OnToggleColLabels, True)
        self.AddCheckItem(menu, "&Editable", self.OnToggleEditing, True)
        self.AddCheckItem(menu, "Ro&w drag-resize", self.OnToggleRowSizing, True)
        self.AddCheckItem(menu, "C&ol drag-resize", self.OnToggleColSizing, True)
        self.AddCheckItem(menu, "Row label drag-resize", self.OnToggleRowLabelSizing)
        self.AddCheckItem(menu, "Col label drag-resize", self.OnToggleColLabelSizing)
        self.rowMovingItem = self.AddCheckItem(menu, "Row drag-move", self.OnToggleRowMoving)
        self.colMovingItem = self.AddCheckItem(menu, "Col drag-&move", self.OnToggleColMoving)
        self.AddCheckItem(menu, "Col hiding popup menu", self.OnToggleColHiding, True)
        self.AddCheckItem(menu, "&Grid drag-resize", self.OnToggleGridSizing, True)
        self.AddCheckItem(menu, "&Grid drag-cell", self.OnToggleGridDragCell)
        self.AddCheckItem(menu, "&Grid Lines", self.OnToggleGridLines, True)
        self.AddCheckItem(menu, "&Set Cell Highlight Width...", self.OnSetHighlightWidth)
        self.AddCheckItem(menu, "&Set Cell RO Highlight Width...", self.OnSetROHighlightWidth)
        self.AddCheckItem(menu, "&Auto-size cols", self.OnAutoSizeCols)
        self.AddCheckItem(menu, "&Overflow cells", self.OnCellOverflow, True)
        self.AddCheckItem(menu, "&Resize cell (7,1)", self.OnResizeCell)
        self.AddCheckItem(menu, "Toggle Chec&kered Cells\tCtrl+Shift+K",
                          self.OnToggleCheckeredCells)
        self.AddCheckItem(menu, "Toggle Co&loured Cells\tCtrl+Shift+L",
                          self.OnToggleColouredCells)
        self.AddItem(menu, "&Hide column A", self.OnHideCol)
        self.AddItem(menu, "&Show column A", self.OnShowCol)
        self.AddItem(menu, "&Hide row 2", self.OnHideRow)
        self.AddItem(menu, "&Show row 2", self.OnShowRow)

        rowLabelMenu = wx.Menu()
        self.AddRadioItem(rowLabelMenu, "&Horizontal", self.OnRowLabelHorizAlignment)
        self.AddRadioItem(rowLabelMenu, "&Vertical", self.OnRowLabelVertAlignment)
        menu.AppendSubMenu(rowLabelMenu, "R&ow label alignment",
                           "Change alignment of row labels")

        colLabelMenu = wx.Menu()
        self.AddRadioItem(colLabelMenu, "&Horizontal", self.OnColLabelHorizAlignment)
        self.AddRadioItem(colLabelMenu, "&Vertical", self.OnColLabelVertAlignment)
        menu.AppendSubMenu(colLabelMenu, "Col l&abel alignment",
                           "Change alignment of col labels")

        cornerLabelMenu = wx.Menu()
        self.AddRadioItem(cornerLabelMenu, "&Horizontal", self.OnCornerLabelHorizAlignment)
        self.AddRadioItem(cornerLabelMenu, "&Vertical", self.OnCornerLabelVertAlignment)
        menu.AppendSubMenu(cornerLabelMenu, "Corner label alignment",
                           "Change alignment of corner label")
        self.AddItem(menu, "Toggle corner label orientation",
                     self.OnToggleCornerLabelOrientation)

        colHeaderMenu = wx.Menu()
        self.AddRadioItem(colHeaderMenu, "&Default", self.OnDefaultColHeader)
        self.AddRadioItem(colHeaderMenu, "&Native", self.OnNativeColHeader)
        self.AddRadioItem(colHeaderMenu, "Native-&like", self.OnNativeColLabels)
        self.AddRadioItem(colHeaderMenu, "&Custom", self.OnCustomColHeader)
        menu.AppendSubMenu(colHeaderMenu, "Col header style",
                           "Change style of col header")

        tabMenu = wx.Menu()
        self.AddRadioItem(tabMenu, "&Stop at the boundary", self.OnTabStop)
        self.AddRadioItem(tabMenu, "&Wrap at the boundary", self.OnTabWrap)
        self.AddRadioItem(tabMenu, "&Leave the grid", self.OnTabLeave)
        self.AddRadioItem(tabMenu, "&Custom tab handler", self.OnTabCustom)
        menu.AppendSubMenu(tabMenu, "&Tab behaviour")
        return menu

    def CreateColourMenu(self):
        menu = wx.Menu()
        self.AddItem(menu, "Set &label colour...", self.OnSetLabelColour)
        self.AddItem(menu, "Set label &text colour...", self.OnSetLabelTextColour)
        self.AddItem(menu, "Set label fo&nt...", self.OnSetLabelFont)
        self.AddItem(menu, "&Grid line colour...", self.OnSetGridLineColour)
        self.AddItem(menu, "Set cell &foreground colour...", self.OnSetCellFgColour)
        self.AddItem(menu, "Set cell &background colour...", self.OnSetCellBgColour)
        self.AddItem(menu, "Set cell &highlight colour...", self.OnSetCellHighlightColour)
        self.AddItem(menu, "Set selection f&oreground colour...", self.OnSetSelectionFgColour)
        self.AddItem(menu, "Set selection b&ackground colour...", self.OnSetSelectionBgColour)
        self.AddItem(menu, "Set f&rozen border colour...", self.OnSetFrozenBorderColour)
        return menu

    def CreateEditMenu(self):
        menu = wx.Menu()
        self.AddItem(menu, "Insert &rows\tCtrl+I", self.OnInsertRows)
        self.AddItem(menu, "Insert &columns\tCtrl+Shift+I", self.OnInsertCols)
        self.AddItem(menu, "Delete selected ro&ws\tCtrl+D", self.OnDeleteSelectedRows)
        self.AddItem(menu, "Delete selected co&ls\tCtrl+Shift+D", self.OnDeleteSelectedCols)
        self.AddItem(menu, "Cl&ear grid cell contents", self.OnClearGrid)
        self.AddItem(menu, "&Edit current cell", self.OnEditCell)
        self.AddItem(menu, "&Set corner label...", self.OnSetCornerLabelValue)
        self.freezeItem = self.AddCheckItem(menu, "Freeze up to cursor\tCtrl-F",
                                            self.OnFreezeOrThaw)
        return menu

    def CreateSelectMenu(self):
        menu = wx.Menu()
        overlayItem = menu.AppendSubMenu(self.CreateOverlayMenu(), "&Overlay selection")
        overlayItem.Enable(HAS_OVERLAY_OPTIONS)
        menu.AppendSeparator()
        self.AddCheckItem(menu, "Add new cells to the selection", self.OnAddToSelectToggle,
                          help="When off, old selection is deselected before "
                               "selecting the new cells")
        menu.AppendSeparator()
        self.AddItem(menu, "Select all", self.OnSelectAll)
        self.AddItem(menu, "Select row 2", self.OnSelectRow)
        self.AddItem(menu, "Select col 2", self.OnSelectCol)
        self.AddItem(menu, "Select cell (3, 1)", self.OnSelectSingleCell)
        menu.AppendSeparator()
        self.AddItem(menu, "Deselect all", self.OnDeselectAll)
        self.AddItem(menu, "Deselect row 2", self.OnDeselectRow)
        self.AddItem(menu, "Deselect col 2", self.OnDeselectCol)
        self.AddItem(menu, "Deselect cell (3, 1)", self.OnDeselectCell)
        menu.AppendSeparator()
        self.AddItem(menu, "&Show current selection\tCtrl-S", self.OnShowSelection)

        modeMenu = wx.Menu()
        self.AddItem(modeMenu, "Select &cells", self.OnSelectCells)
        self.AddItem(modeMenu, "Select &rows", self.OnSelectRows)
        self.AddItem(modeMenu, "Select col&umns", self.OnSelectCols)
        self.AddItem(modeMenu, "Select rows &or columns", self.OnSelectRowsOrCols)
        self.AddItem(modeMenu, "&Disallow selection", self.OnSelectNone)
        menu.AppendSubMenu(modeMenu, "Change &selection mode", "Change selection mode")
        return menu

    def CreateOverlayMenu(self):
        menu = wx.Menu()

        def AddOption(text):
            return self.AddCheckItem(menu, text, self.OnOverlayOptions)

        self.overlayEnable = AddOption("&Use overlay selection\tCtrl+Shift+O")
        menu.AppendSeparator()
        self.overlaySelectedCells = AddOption("Show over &selected cells")
        self.overlayCurrentCell = AddOption("Show over &current cell")
        menu.AppendSeparator()
        self.overlayWithoutFocus = AddOption("Show without &focus")
        self.overlayChangeColour = AddOption("Change colour &without focus")
        menu.AppendSeparator()
        self.overlayRowLabels = AddOption("Highlight &row labels")
        self.overlayColLabels = AddOption("Highlight co&lumn labels")
        self.overlayRowLabelsEntireCols = AddOption("Highlight row labels for &entire columns")
        self.overlayColLabelsEntireRows = AddOption("Highlight column labels for e&ntire rows")
        self.overlayMultipleBlocks = AddOption("Highlight labels for &multiple blocks")
        menu.AppendSeparator()
        self.AddItem(menu, "Reset to &defaults", self.OnOverlayReset)

        # Disabling just the submenu would leave the keyboard shortcut active
        for item in menu.GetMenuItems():
            if not item.IsSeparator():
                item.Enable(HAS_OVERLAY_OPTIONS)
        return menu

    def CreateAutosizeMenu(self):
        menu = wx.Menu()
        self.AddItem(menu, "Selected &row data", self.OnAutoSizeRow)
        self.AddItem(menu, "Selected &column data", self.OnAutoSizeCol)
        self.AddItem(menu, "Selected row la&bel", self.OnAutoSizeRowLabel)
        self.AddItem(menu, "Selected column &label", self.OnAutoSizeColLabel)
        self.AddItem(menu, "Column la&bels", self.OnAutoSizeLabelsCol)
        self.AddItem(menu, "Row label&s", self.OnAutoSizeLabelsRow)
        self.AddItem(menu, "Entire &grid", self.OnAutoSizeTable)
        return menu

    #-----------------------------------------------------------------------
    # Initial contents

    def InitGrid(self):
        grid = self.grid

        # this will create a grid and, by default, an associated grid
        # table for strings
        grid.CreateGrid(0, 0)

        # The table owns the provider, but without a reference here the Python
        # part of it would be gone as soon as this method returns
        self.colHeadersProvider = CustomColumnHeadersProvider()
        grid.GetTable().SetAttrProvider(self.colHeadersProvider)

        grid.AppendRows(1000)
        grid.AppendCols(100)

        ir = grid.GetNumberRows()
        grid.DeleteRows(0, ir)
        grid.AppendRows(ir)

        grid.SetRowSize(0, 4*grid.GetDefaultRowSize())
        grid.SetCellValue(0, 0, "Ctrl+Home\nwill go to\nthis cell")

        grid.SetCellValue(0, 1, "A long piece of text to demonstrate wrapping.")
        grid.SetCellRenderer(0, 1, wx.grid.GridCellAutoWrapStringRenderer())
        grid.SetCellEditor(0, 1, wx.grid.GridCellAutoWrapStringEditor())

        grid.SetCellValue(0, 2, "Blah")
        grid.SetCellValue(0, 3, "Read only")
        grid.SetReadOnly(0, 3)

        grid.SetCellValue(0, 4, "Can veto edit this cell")

        grid.SetColSize(10, self.FromDIP(150))
        grid.SetCellValue(0, 10,
                          "abcdefghijklmnopqrstuvwxyz0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ\n\n"
                          "With tabs :\n"
                          "Home,\t\thome\t\t\tagain\n"
                          "Long word at start :\n"
                          "ILikeToBeHereWhen I can\n"
                          "Long word in the middle :\n"
                          "When IComeHome,ColdAnd tired\n"
                          "Long last word :\n"
                          "It's GoodToWarmMyBonesBesideTheFire")
        grid.SetCellRenderer(0, 10, wx.grid.GridCellAutoWrapStringRenderer())
        grid.SetCellEditor(0, 10, wx.grid.GridCellAutoWrapStringEditor())
        grid.SetCellValue(0, 11, "K1 cell editor blocker")

        grid.SetCellValue(0, 5, "Press\nCtrl+arrow\nto skip over\ncells")

        endRow = grid.GetNumberRows() - 1
        endCol = grid.GetNumberCols() - 1

        grid.SetRowSize(endRow, 4*grid.GetDefaultRowSize())
        grid.SetCellValue(endRow - 1, endCol - 1, "Test background colour setting")
        grid.SetCellBackgroundColour(endRow - 1, endCol, wx.Colour(255, 127, 127))
        grid.SetCellBackgroundColour(endRow, endCol - 1, wx.Colour(255, 127, 127))
        grid.SetCellValue(endRow, endCol, "Ctrl+End\nwill go to\nthis cell")
        grid.SetCellValue(1, 0, "This default cell will overflow into neighboring cells, "
                                "but not if you turn overflow off.")

        grid.SetCellValue(2, 0, "This one always overflows")
        grid.SetCellFitMode(2, 0, wx.grid.GridFitMode.Overflow())

        grid.SetCellTextColour(1, 2, wx.RED)
        grid.SetCellBackgroundColour(1, 2, wx.GREEN)

        grid.SetCellValue(1, 4, "I'm in the middle")

        grid.SetCellValue(2, 2, "red")

        grid.SetCellTextColour(2, 2, wx.RED)
        grid.SetCellValue(3, 3, "green on grey")
        grid.SetCellTextColour(3, 3, wx.GREEN)
        grid.SetCellBackgroundColour(3, 3, wx.LIGHT_GREY)

        grid.SetCellValue(4, 4, "a weird looking cell")
        grid.SetCellAlignment(4, 4, wx.ALIGN_CENTRE, wx.ALIGN_CENTRE)
        grid.SetCellRenderer(4, 4, MyGridCellRenderer())

        grid.SetCellValue(4, 5, "3")
        grid.SetCellRenderer(4, 5, MyGridStarRenderer())
        grid.SetCellEditor(4, 5, MyGridStarEditor())

        grid.SetCellRenderer(3, 0, wx.grid.GridCellBoolRenderer())
        grid.SetCellEditor(3, 0, wx.grid.GridCellBoolEditor())
        grid.SetCellBackgroundColour(3, 0, wx.Colour(255, 127, 127))

        grid.SetCellRenderer(3, 1, wx.grid.GridCellBoolRenderer())
        grid.SetCellEditor(3, 1, wx.grid.GridCellBoolEditor())
        grid.SetCellValue(3, 1, "1")

        attr = wx.grid.GridCellAttr()
        attr.SetTextColour(wx.BLUE)
        grid.SetColAttr(5, attr)
        attr = wx.grid.GridCellAttr()
        attr.SetBackgroundColour(wx.RED)
        grid.SetRowAttr(5, attr)

        grid.SetCellValue(2, 4, "a wider column")
        grid.SetColSize(4, 3*grid.GetDefaultColSize()//2)
        grid.SetColMinimalWidth(4, grid.GetColSize(4))

        grid.SetCellTextColour(5, 8, wx.GREEN)
        grid.SetCellValue(5, 8, "Bg from row attr\nText col from cell attr")
        grid.SetCellValue(5, 5, "Bg from row attr Text col from col attr and this text is "
                                "so long that it covers over many many empty cells but is "
                                "broken by one that isn't")

        # Some numeric columns with different formatting.
        grid.SetColFormatFloat(6)
        grid.SetReadOnly(0, 6)
        grid.SetCellValue(0, 6, "Default\nfloat format")
        grid.SetCellValue(1, 6, f"{3.1415:g}")
        grid.SetCellValue(2, 6, f"{1415.0:g}")
        grid.SetCellValue(3, 6, f"{12345.67890:g}")

        grid.SetColFormatFloat(7, 6, 2)
        grid.SetReadOnly(0, 7)
        grid.SetCellValue(0, 7, "Width 6\nprecision 2")
        grid.SetCellValue(1, 7, f"{3.1415:g}")
        grid.SetCellValue(2, 7, f"{1415.0:g}")
        grid.SetCellValue(3, 7, f"{12345.67890:g}")

        grid.SetColFormatCustom(8, f"{wx.grid.GRID_VALUE_FLOAT}:-1,4,g")
        grid.SetReadOnly(0, 8)
        grid.SetCellValue(0, 8, "Compact\nformat")
        grid.SetCellValue(1, 8, "31415e-4")
        grid.SetCellValue(2, 8, "1415")
        grid.SetCellValue(3, 8, "123456789e-4")

        grid.SetColFormatNumber(9)
        grid.SetReadOnly(0, 9)
        grid.SetCellValue(0, 9, "Integer\ncolumn")
        grid.SetCellValue(1, 9, "17")
        grid.SetCellValue(2, 9, "0")
        grid.SetCellEditor(2, 9, wx.grid.GridCellNumberEditor(0, 100))
        grid.SetCellValue(2, 10, "<- This cell uses [0, 100] range")
        grid.SetCellValue(3, 9, "-666")
        grid.SetCellAlignment(3, 9, wx.ALIGN_CENTRE, wx.ALIGN_TOP)
        grid.SetCellValue(3, 10, "<- This numeric cell should be centred")

        grid.SetReadOnly(0, 13)
        grid.SetCellValue(0, 13, "Localized date\ncolumn")
        grid.SetColFormatDate(13)                   # Localized by default.
        grid.SetCellValue(1, 13, "Today")
        grid.SetReadOnly(0, 14)
        grid.SetCellValue(0, 14, "ISO 8601 date\ncolumn")
        grid.SetColFormatDate(14, "%Y-%m-%d")       # ISO 8601 date format.
        grid.SetCellValue(1, 14, "Tomorrow")

        grid.SetCellValue(13, 0, "Date cell:")
        grid.SetCellValue(13, 1, "Today")
        grid.SetCellRenderer(13, 1, wx.grid.GridCellDateRenderer())
        grid.SetCellEditor(13, 1, wx.grid.GridCellDateEditor())
        grid.SetCellValue(14, 0, "ISO date cell:")
        grid.SetCellValue(14, 1, "Tomorrow")
        grid.SetCellRenderer(14, 1, wx.grid.GridCellDateRenderer("%Y-%m-%d"))
        grid.SetCellEditor(14, 1, wx.grid.GridCellDateEditor())

        grid.SetCellValue(13, 3, "String using default ellipsization")
        grid.SetCellFitMode(13, 3, wx.grid.GridFitMode.Ellipsize())

        grid.SetCellValue(13, 4, "String ellipsized in the middle")
        grid.SetCellFitMode(13, 4, wx.grid.GridFitMode.Ellipsize(wx.ELLIPSIZE_MIDDLE))

        choices = ["Please select a choice",
                   "This takes two cells",
                   "Another choice"]
        grid.SetCellEditor(4, 2, wx.grid.GridCellChoiceEditor(choices))
        grid.SetCellSize(4, 2, 1, 2)
        grid.SetCellValue(4, 2, choices[0])
        grid.SetCellOverflow(4, 2, False)

        grid.SetCellSize(7, 1, 3, 4)
        grid.SetCellAlignment(7, 1, wx.ALIGN_CENTRE, wx.ALIGN_CENTRE)
        grid.SetCellValue(7, 1, "Big box!")

        # create a separator-like row: it's grey and it's non-resizable
        grid.DisableRowResize(10)
        grid.SetRowSize(10, 3*grid.GetDefaultRowSize()//2)
        attr = wx.grid.GridCellAttr()
        attr.SetBackgroundColour(wx.LIGHT_GREY)
        attr.SetAlignment(wx.ALIGN_INVALID, wx.ALIGN_CENTRE)
        grid.SetRowAttr(10, attr)
        grid.SetCellValue(10, 0, "You can't resize this row interactively -- try it")

        # this does exactly nothing except testing that SetAttr() handles None
        # attributes and does reference counting correctly
        grid.SetAttr(11, 11, None)
        grid.SetAttr(11, 11, wx.grid.GridCellAttr())
        grid.SetAttr(11, 11, None)

        if HAS_OVERLAY_OPTIONS:
            self.UpdateOverlayMenu()

    def BindGridEvents(self):
        grid = self.grid
        grid.Bind(wx.grid.EVT_GRID_LABEL_LEFT_CLICK, self.OnLabelLeftClick)
        grid.Bind(wx.grid.EVT_GRID_CELL_LEFT_CLICK, self.OnCellLeftClick)
        grid.Bind(wx.grid.EVT_GRID_ROW_SIZE, self.OnRowSize)
        grid.Bind(wx.grid.EVT_GRID_COL_SIZE, self.OnColSize)
        grid.Bind(wx.grid.EVT_GRID_COL_AUTO_SIZE, self.OnColAutoSize)
        grid.Bind(EVT_GRID_ROW_LABEL_SIZE, self.OnRowLabelSize)
        grid.Bind(EVT_GRID_COL_LABEL_SIZE, self.OnColLabelSize)
        grid.Bind(wx.grid.EVT_GRID_ROW_MOVE, self.OnRowMove)
        grid.Bind(wx.grid.EVT_GRID_COL_MOVE, self.OnColMove)
        grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self.OnSelectCell)
        grid.Bind(wx.grid.EVT_GRID_RANGE_SELECTING, self.OnRangeSelecting)
        grid.Bind(wx.grid.EVT_GRID_RANGE_SELECTED, self.OnRangeSelected)
        grid.Bind(wx.grid.EVT_GRID_CELL_CHANGING, self.OnCellValueChanging)
        grid.Bind(wx.grid.EVT_GRID_CELL_CHANGED, self.OnCellValueChanged)
        grid.Bind(wx.grid.EVT_GRID_CELL_BEGIN_DRAG, self.OnCellBeginDrag)
        grid.Bind(wx.grid.EVT_GRID_EDITOR_SHOWN, self.OnEditorShown)
        grid.Bind(wx.grid.EVT_GRID_EDITOR_HIDDEN, self.OnEditorHidden)
        grid.Bind(wx.EVT_CONTEXT_MENU, self.OnGridContextMenu, id=grid.GetId())

    def OnDestroy(self, evt):
        # The log target must not be used any more once its control is gone
        if evt.GetEventObject() is self:
            wx.Log.SetActiveTarget(self.logOld)
        evt.Skip()

    #-----------------------------------------------------------------------
    # Grid menu

    def OnToggleRowLabels(self, evt):
        self.grid.SetRowLabelSize(self.grid.GetDefaultRowLabelSize()
                                  if evt.IsChecked() else 0)

    def OnToggleColLabels(self, evt):
        self.grid.SetColLabelSize(self.grid.GetDefaultColLabelSize()
                                  if evt.IsChecked() else 0)

    def OnToggleEditing(self, evt):
        self.grid.EnableEditing(evt.IsChecked())

    def OnToggleRowSizing(self, evt):
        self.grid.EnableDragRowSize(evt.IsChecked())

    def OnToggleColSizing(self, evt):
        self.grid.EnableDragColSize(evt.IsChecked())

    def OnToggleRowLabelSizing(self, evt):
        self.grid.EnableDragRowLabelSize(evt.IsChecked())

    def OnToggleColLabelSizing(self, evt):
        self.grid.EnableDragColLabelSize(evt.IsChecked())

    def OnToggleRowMoving(self, evt):
        self.grid.EnableDragRowMove(evt.IsChecked())

    def OnToggleColMoving(self, evt):
        self.grid.EnableDragColMove(evt.IsChecked())

    def OnToggleColHiding(self, evt):
        if not self.grid.EnableHidingColumns(evt.IsChecked()):
            self.GetMenuBar().Check(evt.GetId(), self.grid.CanHideColumns())

    def OnToggleGridSizing(self, evt):
        self.grid.EnableDragGridSize(evt.IsChecked())

    def OnToggleGridDragCell(self, evt):
        self.grid.EnableDragCell(evt.IsChecked())

    def OnToggleGridLines(self, evt):
        self.grid.EnableGridLines(evt.IsChecked())

    def AskPenWidth(self, current):
        """Return the pen width chosen by the user or None."""
        with wx.SingleChoiceDialog(self, "Choose the thickness of the highlight pen:",
                                   "Pen Width", [str(i) for i in range(11)]) as dlg:
            dlg.SetSelection(current)
            if dlg.ShowModal() == wx.ID_OK:
                return dlg.GetSelection()
        return None

    def OnSetHighlightWidth(self, evt):
        width = self.AskPenWidth(self.grid.GetCellHighlightPenWidth())
        if width is not None:
            self.grid.SetCellHighlightPenWidth(width)

    def OnSetROHighlightWidth(self, evt):
        width = self.AskPenWidth(self.grid.GetCellHighlightROPenWidth())
        if width is not None:
            self.grid.SetCellHighlightROPenWidth(width)

    def OnAutoSizeCols(self, evt):
        self.grid.AutoSizeColumns()
        self.grid.Refresh()

    def OnCellOverflow(self, evt):
        self.grid.SetDefaultCellOverflow(evt.IsChecked())
        self.grid.Refresh()

    def OnResizeCell(self, evt):
        row, col = self.GetMainCell(7, 1)
        if (row, col) != (7, 1):
            # Covered by another merged cell that was moved here by inserting
            # or deleting rows or columns, so split that one first
            self.grid.SetCellSize(row, col, 1, 1)
        self.grid.SetCellSize(7, 1, 5 if evt.IsChecked() else 1, 5)
        self.FixMergedCells()
        self.grid.Refresh()

    def GetMainCell(self, row, col):
        """Return the cell covering this one or the cell itself if not covered."""
        rows, cols = self.grid.GetCellSize((row, col))
        if rows < 1 or cols < 1:
            # the size of a covered cell is the offset of the main cell
            return max(row + rows, 0), max(col + cols, 0)
        return row, col

    def FixMergedCells(self):
        """
        Inserting or deleting rows or columns within a merged cell, or merging
        cells overlapping another merged cell, leaves cells behind which claim
        to be covered by a cell that doesn't cover them. Reset these, as
        Grid.AutoSize() may crash with a division by zero because of them.
        """
        for row in range(self.grid.GetNumberRows()):
            for col in range(self.grid.GetNumberCols()):
                mainRow, mainCol = self.GetMainCell(row, col)
                if (mainRow, mainCol) == (row, col):
                    continue
                rows, cols = self.grid.GetCellSize((mainRow, mainCol))
                if row >= mainRow + rows or col >= mainCol + cols:
                    attr = self.grid.GetOrCreateCellAttr(row, col)
                    attr.SetSize(1, 1)
                    attr.DecRef()

    def OnToggleCheckeredCells(self, evt):
        # Note that, for shared attribute testing purposes, a cell's complete
        # attribute is destructively overwritten (except for merged cells).
        grid = self.grid
        attr = None
        if evt.IsChecked():
            attr = wx.grid.GridCellAttr()
            attr.SetBackgroundColour(wx.LIGHT_GREY)

        for row in range(grid.GetNumberRows()):
            for col in range(row % 2, grid.GetNumberCols(), 2):
                # Skip overwriting attributes of merged cells.
                if grid.GetCellSize((row, col)) != (1, 1):
                    continue
                if attr:
                    attr.IncRef()       # SetAttr() takes over one reference
                grid.SetAttr(row, col, attr)
        if attr:
            attr.DecRef()               # release our own reference

        grid.Refresh()

    def OnToggleColouredCells(self, evt):
        # Only the background colour changes here.
        grid = self.grid
        bgCol = grid.GetDefaultCellBackgroundColour()

        def Component(value):
            value &= 0xff
            return value*2 if value < 128 else (255 - value*2) & 0xff

        for row in range(grid.GetNumberRows()):
            for col in range(grid.GetNumberCols()):
                if evt.IsChecked():
                    bgCol = wx.Colour(Component(127 + row*4 + col//4),
                                      Component(col*4 + row//8),
                                      Component((row ^ col)*4))
                grid.SetCellBackgroundColour(row, col, bgCol)

        grid.Refresh()

    def OnHideCol(self, evt):
        self.grid.HideCol(0)

    def OnShowCol(self, evt):
        self.grid.ShowCol(0)

    def OnHideRow(self, evt):
        self.grid.HideRow(1)

    def OnShowRow(self, evt):
        self.grid.ShowRow(1)

    # The alignment commands cycle through these values
    NEXT_HORIZ = {wx.ALIGN_LEFT: wx.ALIGN_CENTRE,
                  wx.ALIGN_CENTRE: wx.ALIGN_RIGHT,
                  wx.ALIGN_RIGHT: wx.ALIGN_LEFT}
    NEXT_VERT = {wx.ALIGN_TOP: wx.ALIGN_CENTRE,
                 wx.ALIGN_CENTRE: wx.ALIGN_BOTTOM,
                 wx.ALIGN_BOTTOM: wx.ALIGN_TOP}

    def OnRowLabelHorizAlignment(self, evt):
        horiz, vert = self.grid.GetRowLabelAlignment()
        self.grid.SetRowLabelAlignment(self.NEXT_HORIZ.get(horiz, horiz), vert)

    def OnRowLabelVertAlignment(self, evt):
        horiz, vert = self.grid.GetRowLabelAlignment()
        self.grid.SetRowLabelAlignment(horiz, self.NEXT_VERT.get(vert, vert))

    def OnColLabelHorizAlignment(self, evt):
        horiz, vert = self.grid.GetColLabelAlignment()
        self.grid.SetColLabelAlignment(self.NEXT_HORIZ.get(horiz, horiz), vert)

    def OnColLabelVertAlignment(self, evt):
        horiz, vert = self.grid.GetColLabelAlignment()
        self.grid.SetColLabelAlignment(horiz, self.NEXT_VERT.get(vert, vert))

    def OnCornerLabelHorizAlignment(self, evt):
        horiz, vert = self.grid.GetCornerLabelAlignment()
        self.grid.SetCornerLabelAlignment(self.NEXT_HORIZ.get(horiz, horiz), vert)

    def OnCornerLabelVertAlignment(self, evt):
        horiz, vert = self.grid.GetCornerLabelAlignment()
        self.grid.SetCornerLabelAlignment(horiz, self.NEXT_VERT.get(vert, vert))

    def OnToggleCornerLabelOrientation(self, evt):
        if self.grid.GetCornerLabelTextOrientation() == wx.HORIZONTAL:
            self.grid.SetCornerLabelTextOrientation(wx.VERTICAL)
        else:
            self.grid.SetCornerLabelTextOrientation(wx.HORIZONTAL)

    def OnDefaultColHeader(self, evt):
        self.colHeadersProvider.UseCustomColHeaders(False)
        self.grid.UseNativeColHeader(False)
        self.grid.SetUseNativeColLabels(False)

    def OnNativeColHeader(self, evt):
        self.colHeadersProvider.UseCustomColHeaders(False)
        self.grid.UseNativeColHeader(True)

    def OnNativeColLabels(self, evt):
        self.colHeadersProvider.UseCustomColHeaders(False)
        self.grid.UseNativeColHeader(False)
        self.grid.SetUseNativeColLabels(True)

    def OnCustomColHeader(self, evt):
        self.colHeadersProvider.UseCustomColHeaders(True)
        self.grid.UseNativeColHeader(False)
        self.grid.SetUseNativeColLabels(False)

    def SetTabBehaviour(self, behaviour):
        # To make any built-in behaviour work, we need to disable the custom TAB
        # handler, otherwise it would be overriding them.
        self.grid.Unbind(wx.grid.EVT_GRID_TABBING, handler=self.OnGridCustomTab)
        self.grid.SetTabBehaviour(behaviour)

    def OnTabStop(self, evt):
        self.SetTabBehaviour(wx.grid.Grid.Tab_Stop)

    def OnTabWrap(self, evt):
        self.SetTabBehaviour(wx.grid.Grid.Tab_Wrap)

    def OnTabLeave(self, evt):
        self.SetTabBehaviour(wx.grid.Grid.Tab_Leave)

    def OnTabCustom(self, evt):
        # Don't bind it twice when the command is selected again
        self.grid.Unbind(wx.grid.EVT_GRID_TABBING, handler=self.OnGridCustomTab)
        self.grid.Bind(wx.grid.EVT_GRID_TABBING, self.OnGridCustomTab)

    def OnGridCustomTab(self, evt):
        # just for testing, make the cursor move up and down instead of the
        # usual left and right
        row = self.grid.GetGridCursorRow()
        if evt.ShiftDown():
            if row > 0:
                self.grid.MoveCursorUp(False)
        elif row < self.grid.GetNumberRows() - 1:
            self.grid.MoveCursorDown(False)

    #-----------------------------------------------------------------------
    # Colours menu

    def OnSetLabelColour(self, evt):
        colour = wx.GetColourFromUser(self)
        if colour.IsOk():
            self.grid.SetLabelBackgroundColour(colour)

    def OnSetLabelTextColour(self, evt):
        colour = wx.GetColourFromUser(self)
        if colour.IsOk():
            self.grid.SetLabelTextColour(colour)

    def OnSetLabelFont(self, evt):
        font = wx.GetFontFromUser(self)
        if font.IsOk():
            self.grid.SetLabelFont(font)

    def OnSetGridLineColour(self, evt):
        colour = wx.GetColourFromUser(self)
        if colour.IsOk():
            self.grid.SetGridLineColour(colour)

    def OnSetCellFgColour(self, evt):
        colour = wx.GetColourFromUser(self)
        if colour.IsOk():
            self.grid.SetDefaultCellTextColour(colour)
            self.grid.Refresh()

    def OnSetCellBgColour(self, evt):
        colour = wx.GetColourFromUser(self)
        if colour.IsOk():
            self.grid.SetDefaultCellBackgroundColour(colour)
            # Check the Refresh() method by passing it a rectangle which
            # exactly fits the grid.
            self.grid.Refresh(True, wx.Rect(wx.Point(0, 0), self.grid.GetSize()))

    def OnSetCellHighlightColour(self, evt):
        colour = wx.GetColourFromUser(self)
        if colour.IsOk():
            self.grid.SetCellHighlightColour(colour)
            self.grid.Refresh()

    def OnSetSelectionFgColour(self, evt):
        colour = wx.GetColourFromUser(self)
        if colour.IsOk():
            self.grid.SetSelectionForeground(colour)
            self.grid.Refresh()

    def OnSetSelectionBgColour(self, evt):
        colour = wx.GetColourFromUser(self)
        if colour.IsOk():
            self.grid.SetSelectionBackground(colour)
            self.grid.Refresh()

    def OnSetFrozenBorderColour(self, evt):
        colour = wx.GetColourFromUser(self)
        if colour.IsOk():
            self.grid.SetGridFrozenBorderColour(colour)
            self.grid.Refresh()

    #-----------------------------------------------------------------------
    # Edit menu

    def GetInsertRange(self, first, last, cursor):
        """
        Return position and count for inserting rows or columns. Only do
        multiple insertions if there is a single consecutive selection
        (mimicking LibreOffice), otherwise do a single insertion at the cursor.
        """
        blocks = list(self.grid.GetSelectedBlocks())
        if len(blocks) == 1:
            pos = first(blocks[0])
            return pos, last(blocks[0]) - pos + 1
        return cursor, 1

    def GetSelectedRuns(self, first, last):
        """
        Return position and count for each run of consecutive rows or columns
        touched by the selection, in the order in which to delete them, i.e.
        starting with the last one.
        """
        selected = set()
        for block in self.grid.GetSelectedBlocks():
            selected.update(range(first(block), last(block) + 1))

        runs = []
        for n in sorted(selected, reverse=True):
            if runs and runs[-1][0] == n + 1:
                runs[-1] = (n, runs[-1][1] + 1)
            else:
                runs.append((n, 1))
        return runs

    def OnInsertRows(self, evt):
        block = wx.grid.GridBlockCoords
        pos, count = self.GetInsertRange(block.GetTopRow, block.GetBottomRow,
                                         self.grid.GetGridCursorRow())
        self.grid.InsertRows(pos, count)
        self.FixMergedCells()

    def OnInsertCols(self, evt):
        block = wx.grid.GridBlockCoords
        pos, count = self.GetInsertRange(block.GetLeftCol, block.GetRightCol,
                                         self.grid.GetGridCursorCol())
        self.grid.InsertCols(pos, count)
        self.FixMergedCells()

    def OnDeleteSelectedRows(self, evt):
        block = wx.grid.GridBlockCoords
        with wx.grid.GridUpdateLocker(self.grid):
            for pos, count in self.GetSelectedRuns(block.GetTopRow, block.GetBottomRow):
                self.grid.DeleteRows(pos, count)
            self.FixMergedCells()

    def OnDeleteSelectedCols(self, evt):
        block = wx.grid.GridBlockCoords
        with wx.grid.GridUpdateLocker(self.grid):
            for pos, count in self.GetSelectedRuns(block.GetLeftCol, block.GetRightCol):
                self.grid.DeleteCols(pos, count)
            self.FixMergedCells()

    def OnClearGrid(self, evt):
        self.grid.ClearGrid()

    def OnEditCell(self, evt):
        self.grid.EnableCellEditControl()

    def OnSetCornerLabelValue(self, evt):
        with wx.TextEntryDialog(self, "Please enter corner label:", "Please enter a string",
                                self.grid.GetCornerLabelValue(), wx.OK | wx.CANCEL) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                self.grid.SetCornerLabelValue(dlg.GetValue())

    def OnFreezeOrThaw(self, evt):
        if evt.IsChecked():
            if not self.grid.FreezeTo(self.grid.GetGridCursorCoords()):
                wx.LogMessage("Failed to freeze the grid.")
                self.freezeItem.Check(False)
                return
            wx.LogMessage("Grid is now frozen")
        else:
            # This never fails.
            self.grid.FreezeTo(0, 0)
            wx.LogMessage("Grid is now thawed")

        self.colMovingItem.Enable(not self.grid.IsFrozen())
        self.rowMovingItem.Enable(not self.grid.IsFrozen())

    #-----------------------------------------------------------------------
    # Select menu

    def OnOverlayOptions(self, evt):
        options = wx.grid.GridOverlayOptions()
        options.Enable(self.overlayEnable.IsChecked())
        options.ShowSelectedCells(self.overlaySelectedCells.IsChecked())
        options.ShowCurrentCell(self.overlayCurrentCell.IsChecked())
        options.ShowWithoutFocus(self.overlayWithoutFocus.IsChecked())
        options.HighlightRowLabels(self.overlayRowLabels.IsChecked())
        options.HighlightColLabels(self.overlayColLabels.IsChecked())
        options.HighlightRowLabelsForEntireCols(self.overlayRowLabelsEntireCols.IsChecked())
        options.HighlightColLabelsForEntireRows(self.overlayColLabelsEntireRows.IsChecked())
        options.HighlightLabelsForMultipleBlocks(self.overlayMultipleBlocks.IsChecked())
        if self.overlayChangeColour.IsChecked():
            options.ChangeColourWithoutFocus()

        self.grid.UseOverlaySelection(options)

    def OnOverlayReset(self, evt):
        self.grid.UseOverlaySelection()
        self.UpdateOverlayMenu()

    def UpdateOverlayMenu(self):
        """Update the menu items to correspond to the current overlay options."""
        options = self.grid.GetOverlayOptions()
        self.overlayEnable.Check(options.IsEnabled())
        self.overlaySelectedCells.Check(options.ShouldShowSelectedCells())
        self.overlayCurrentCell.Check(options.ShouldShowCurrentCell())
        self.overlayWithoutFocus.Check(options.ShouldShowWithoutFocus())
        self.overlayChangeColour.Check(options.ShouldChangeColourWithoutFocus())
        self.overlayRowLabels.Check(options.ShouldHighlightRowLabels())
        self.overlayColLabels.Check(options.ShouldHighlightColLabels())
        self.overlayRowLabelsEntireCols.Check(options.ShouldHighlightRowLabelsForEntireCols())
        self.overlayColLabelsEntireRows.Check(options.ShouldHighlightColLabelsForEntireRows())
        self.overlayMultipleBlocks.Check(options.ShouldHighlightLabelsForMultipleBlocks())

    def OnAddToSelectToggle(self, evt):
        self.addToSel = evt.IsChecked()

    def OnSelectAll(self, evt):
        self.grid.SelectAll()

    def OnSelectRow(self, evt):
        self.grid.SelectRow(2, self.addToSel)

    def OnSelectCol(self, evt):
        self.grid.SelectCol(2, self.addToSel)

    def OnSelectSingleCell(self, evt):
        self.grid.SelectBlock(3, 1, 3, 1, self.addToSel)

    def OnDeselectAll(self, evt):
        self.grid.ClearSelection()

    def OnDeselectRow(self, evt):
        self.grid.DeselectRow(2)

    def OnDeselectCol(self, evt):
        self.grid.DeselectCol(2)

    def OnDeselectCell(self, evt):
        self.grid.DeselectCell(3, 1)

    def DescribeBlock(self, block):
        # Show the numbers starting with 1, like the row labels
        top, left, bottom, right = (n + 1 for n in block.Get())

        if left == 1 and right == self.grid.GetNumberCols():
            return f"row {top}" if top == bottom else f"rows {top}..{bottom}"
        if top == 1 and bottom == self.grid.GetNumberRows():
            return f"column {left}" if left == right else f"columns {left}..{right}"
        if top == bottom and left == right:
            return f"cell R{top}C{left}"
        return f"block R{top}C{left} - R{bottom}C{right}"

    def OnShowSelection(self, evt):
        blocks = [self.DescribeBlock(block) for block in self.grid.GetSelectedBlocks()]
        if not blocks:
            wx.LogMessage("No selection")
        elif len(blocks) == 1:
            wx.LogMessage(f"Selection: {blocks[0]}")
        else:
            desc = "\n\t".join(blocks)
            wx.LogMessage(f"{len(blocks)} selected blocks:\n\t{desc}")

    def OnSelectCells(self, evt):
        self.grid.SetSelectionMode(wx.grid.Grid.GridSelectCells)

    def OnSelectRows(self, evt):
        self.grid.SetSelectionMode(wx.grid.Grid.GridSelectRows)

    def OnSelectCols(self, evt):
        self.grid.SetSelectionMode(wx.grid.Grid.GridSelectColumns)

    def OnSelectRowsOrCols(self, evt):
        self.grid.SetSelectionMode(wx.grid.Grid.GridSelectRowsOrColumns)

    def OnSelectNone(self, evt):
        self.grid.SetSelectionMode(wx.grid.Grid.GridSelectNone)

    #-----------------------------------------------------------------------
    # Autosize menu

    def OnAutoSizeRow(self, evt):
        with wx.grid.GridUpdateLocker(self.grid):
            for row in self.grid.GetSelectedRows():
                self.grid.AutoSizeRow(row, False)

    def OnAutoSizeCol(self, evt):
        with wx.grid.GridUpdateLocker(self.grid):
            for col in self.grid.GetSelectedCols():
                self.grid.AutoSizeColumn(col, False)

    def OnAutoSizeRowLabel(self, evt):
        with wx.grid.GridUpdateLocker(self.grid):
            for row in self.grid.GetSelectedRows():
                self.grid.AutoSizeRowLabelSize(row)

    def OnAutoSizeColLabel(self, evt):
        with wx.grid.GridUpdateLocker(self.grid):
            for col in self.grid.GetSelectedCols():
                self.grid.AutoSizeColLabelSize(col)

    def OnAutoSizeLabelsCol(self, evt):
        self.grid.SetColLabelSize(wx.grid.GRID_AUTOSIZE)

    def OnAutoSizeLabelsRow(self, evt):
        self.grid.SetRowLabelSize(wx.grid.GRID_AUTOSIZE)

    def OnAutoSizeTable(self, evt):
        self.grid.AutoSize()
        self.Layout()

    #-----------------------------------------------------------------------
    # Grid events
    #
    # Most handlers must call Skip() if the default processing is wanted, e.g.
    # for highlighting the cells.

    def OnGridContextMenu(self, evt):
        # Even if the grid consists of different subwindows internally, all
        # context menu events should be seen as coming from the grid itself.
        if evt.GetEventObject() is not self.grid:
            wx.LogError("Context menu unexpectedly sent from non-grid window.")
        else:
            x, y = evt.GetPosition()
            wx.LogMessage(f"wxEVT_CONTEXT_MENU in the grid at at ({x}, {y})")
        evt.Skip()

    def OnLabelLeftClick(self, evt):
        if evt.GetRow() != -1:
            msg = f"Left click on row label {evt.GetRow()}"
        elif evt.GetCol() != -1:
            msg = f"Left click on col label {evt.GetCol()}"
        else:
            msg = "Left click on corner label"

        if evt.ShiftDown():
            msg += " (shift down)"
        if evt.ControlDown():
            msg += " (control down)"
        wx.LogMessage(msg)
        evt.Skip()

    def OnCellLeftClick(self, evt):
        wx.LogMessage(f"Left click at row {evt.GetRow()}, col {evt.GetCol()}")
        evt.Skip()

    def OnRowSize(self, evt):
        row = evt.GetRowOrCol()
        wx.LogMessage(f"Resized row {row}, new height = {self.grid.GetRowSize(row)}")
        evt.Skip()

    def OnColSize(self, evt):
        col = evt.GetRowOrCol()
        wx.LogMessage(f"Resized column {col}, new width = {self.grid.GetColSize(col)}")
        evt.Skip()

    def OnColAutoSize(self, evt):
        # Fit odd-numbered columns to their contents while using the default
        # behaviour for the even-numbered ones to be able to see the difference.
        col = evt.GetRowOrCol()
        if col % 2:
            wx.LogMessage(f"Auto-sizing column {col} to fit its contents")
            self.grid.AutoSizeColumn(col)
        else:
            evt.Skip()

    def OnRowLabelSize(self, evt):
        wx.LogMessage(f"Resized row label, new width = {self.grid.GetRowLabelSize()}")
        evt.Skip()

    def OnColLabelSize(self, evt):
        wx.LogMessage(f"Resized column label, new height = {self.grid.GetColLabelSize()}")
        evt.Skip()

    def OnRowMove(self, evt):
        wx.LogMessage(f"Moving row {evt.GetRow()} to {evt.GetNewRow()}")
        evt.Skip()

    def OnColMove(self, evt):
        wx.LogMessage(f"Moving column {evt.GetCol()} to {evt.GetNewCol()}")
        evt.Skip()

    def DescribeKeys(self, evt):
        def Flag(down):
            return "T" if down else "F"

        return (f" ( ControlDown: {Flag(evt.ControlDown())}"
                f", ShiftDown: {Flag(evt.ShiftDown())}"
                f", AltDown: {Flag(evt.AltDown())}"
                f", MetaDown: {Flag(evt.MetaDown())} )")

    def OnSelectCell(self, evt):
        row, col = evt.GetRow(), evt.GetCol()
        msg = "Selected " if evt.Selecting() else "Deselected "
        msg += f"cell at row {row} col {col}" + self.DescribeKeys(evt)

        # Indicate whether this row or column was moved
        rowPos = self.grid.GetRowPos(row)
        if rowPos != row:
            msg += f" *** Row moved, current position: {rowPos}"
        colPos = self.grid.GetColPos(col)
        if colPos != col:
            msg += f" *** Column moved, current position: {colPos}"

        wx.LogMessage(msg)
        evt.Skip()

    def LogRangeSelectEvent(self, evt, suffix):
        msg = "Select" if evt.Selecting() else "Deselect"
        wx.LogMessage(f"{msg}{suffix} cells from row {evt.GetTopRow()} col {evt.GetLeftCol()}"
                      f" to row {evt.GetBottomRow()} col {evt.GetRightCol()}"
                      + self.DescribeKeys(evt))
        evt.Skip()

    def OnRangeSelected(self, evt):
        self.LogRangeSelectEvent(evt, "ed")

    def OnRangeSelecting(self, evt):
        self.LogRangeSelectEvent(evt, "ing")

    def OnCellValueChanging(self, evt):
        row, col = evt.GetRow(), evt.GetCol()
        wx.LogMessage(f"Value of cell at ({row}, {col}): about to change from "
                      f'"{self.grid.GetCellValue(row, col)}" to "{evt.GetString()}"')

        # test how vetoing works
        if evt.GetString() == "42":
            wx.LogMessage("Vetoing the change.")
            evt.Veto()
            return

        evt.Skip()

    def OnCellValueChanged(self, evt):
        row, col = evt.GetRow(), evt.GetCol()
        wx.LogMessage(f"Value of cell at ({row}, {col}) changed and is now "
                      f'"{self.grid.GetCellValue(row, col)}" (was "{evt.GetString()}")')
        evt.Skip()

    def OnCellBeginDrag(self, evt):
        wx.LogMessage(f"Got request to drag cell at row {evt.GetRow()}, col {evt.GetCol()}")
        evt.Skip()

    def OnEditorShown(self, evt):
        if evt.GetCol() == 4 and evt.GetRow() == 0:
            if wx.MessageBox("Are you sure you wish to edit this cell",
                             "Checking", wx.YES_NO) == wx.NO:
                evt.Veto()
                return

        wx.LogMessage("Cell editor shown.")
        evt.Skip()

    def OnEditorHidden(self, evt):
        if evt.GetCol() == 4 and evt.GetRow() == 0:
            if wx.MessageBox("Are you sure you wish to finish editing this cell",
                             "Checking", wx.YES_NO) == wx.NO:
                evt.Veto()
                return

        wx.LogMessage("Cell editor hidden.")
        evt.Skip()

    #-----------------------------------------------------------------------
    # File and Help menu

    def OnVTable(self, evt):
        size = wx.GetNumberFromUser("Size of the table to create", "Size: ",
                                    "wxGridDemo question", self.sizeGrid,
                                    0, 10000000, self)
        if size != -1:
            self.sizeGrid = size
            BigGridFrame(size).Show()

    def OnBugsTable(self, evt):
        BugsGridFrame().Show()

    def OnTabularTable(self, evt):
        TabularGridFrame().Show()

    def OnClear(self, evt):
        self.logWin.Clear()

    def OnQuit(self, evt):
        self.Close(True)

    def OnAbout(self, evt):
        info = wx.adv.AboutDialogInfo()
        info.SetName("wxGrid demo")
        info.SetDescription("wxGrid sample program")
        info.AddDeveloper("Michael Bedward")
        info.AddDeveloper("Julian Smart")
        info.AddDeveloper("Vadim Zeitlin")

        # this is just to force the generic version of the about dialog under
        # wxMSW so that it's easy to test if the grid repaints correctly when
        # it has lost focus and a dialog is moved over it.
        info.SetWebSite("http://www.wxwidgets.org")

        wx.adv.AboutBox(info, self)

    def OnGridRender(self, evt):
        # Render the selected block or, without a selection, a default one.
        # Other selection types are not catered for here.
        topLeft, bottomRight = (0, 0), (8, 6)
        topLefts = self.grid.GetSelectionBlockTopLeft()
        bottomRights = self.grid.GetSelectionBlockBottomRight()
        if self.grid.IsSelection() and len(topLefts) and len(bottomRights):
            topLeft, bottomRight = topLefts[0].Get(), bottomRights[0].Get()
        self.RenderCells(topLeft, bottomRight)

    def OnGridRenderCoords(self, evt):
        self.RenderCells((4, 6), (29, 15))

    def RenderCells(self, topLeft, bottomRight):
        """Draw the cells to a bitmap, using Grid.Render(), and display it."""
        grid = self.grid

        style = 0
        for item, flag in ((self.renderRowLabels, wx.grid.GRID_DRAW_ROWS_HEADER),
                           (self.renderColLabels, wx.grid.GRID_DRAW_COLS_HEADER),
                           (self.renderGridLines, wx.grid.GRID_DRAW_CELL_LINES),
                           (self.renderBorder, wx.grid.GRID_DRAW_BOX_RECT),
                           (self.renderSelection, wx.grid.GRID_DRAW_SELECTION)):
            if item.IsChecked():
                style |= flag

        margin = 50 if self.renderMargin.IsChecked() else 0
        zoom = 1.25 if self.renderZoom.IsChecked() else 1

        # sum the column widths and row heights
        colSizes = grid.GetColSizes()
        rowSizes = grid.GetRowSizes()
        sizeRender = wx.Size(
            sum(colSizes.GetSize(col) for col in range(topLeft[1], bottomRight[1] + 1)),
            sum(rowSizes.GetSize(row) for row in range(topLeft[0], bottomRight[0] + 1)))
        if self.renderRowLabels.IsChecked():
            sizeRender.width += grid.GetRowLabelSize()
        if self.renderColLabels.IsChecked():
            sizeRender.height += grid.GetColLabelSize()
        if sizeRender.width == 0 or sizeRender.height == 0:
            wx.LogMessage("Nothing to render, all the cells are hidden.")
            return
        sizeRender *= zoom

        # delete any existing render frame and create a new one, large enough
        # for the rendered bitmap
        win = wx.FindWindowByName("frameRender")
        if win:
            win.Destroy()

        frame = wx.Frame(self, title="Grid Render", name="frameRender")
        frame.SetClientSize(sizeRender + wx.Size(2*margin, 2*margin))
        canvas = wx.Panel(frame)

        # make a bitmap large enough for any top/left offset
        bmp = wx.Bitmap(sizeRender + wx.Size(margin, margin))
        memDc = wx.MemoryDC(bmp)
        memDc.SetLayoutDirection(self.GetLayoutDirection())

        # default row labels have no background colour so set background
        memDc.SetBackground(wx.Brush(canvas.GetBackgroundColour()))
        memDc.Clear()

        # convert sizeRender to mapping mode units if necessary
        if self.renderLometric.IsChecked():
            memDc.SetMapMode(wx.MM_LOMETRIC)
            sizeRender = wx.Size(memDc.DeviceToLogicalXRel(sizeRender.width),
                                 memDc.DeviceToLogicalYRel(sizeRender.height))

        if self.renderDefaultSize.IsChecked():
            sizeRender = wx.DefaultSize

        grid.Render(memDc, (margin, margin), sizeRender, topLeft, bottomRight, style)

        memDc.SelectObject(wx.NullBitmap)
        self.gridBitmap = bmp

        canvas.Bind(wx.EVT_PAINT, self.OnRenderPaint)
        frame.Show()

    def OnRenderPaint(self, evt):
        dc = wx.PaintDC(evt.GetEventObject())
        if self.gridBitmap:
            dc.DrawBitmap(self.gridBitmap, 0, 0)


#---------------------------------------------------------------------------
# A virtual table, which doesn't store its data in memory

class BigGridTable(wx.grid.GridTableBase):
    def __init__(self, sizeGrid):
        super().__init__()
        self.sizeGrid = sizeGrid

    def GetNumberRows(self):
        return self.sizeGrid

    def GetNumberCols(self):
        return self.sizeGrid

    def GetValue(self, row, col):
        return f"({row}, {col})"

    def SetValue(self, row, col, value):
        pass        # ignore

    def IsEmptyCell(self, row, col):
        return False


class BigGridFrame(wx.Frame):
    def __init__(self, sizeGrid):
        super().__init__(None, title="Plugin Virtual Table")
        grid = wx.grid.Grid(self)
        # Use SetTable() to pass a table to the grid: AssignTable() doesn't
        # take over the ownership from Python.
        grid.SetTable(BigGridTable(sizeGrid), takeOwnership=True)
        #grid.AssignTable(BigGridTable(sizeGrid))
        self.SetClientSize(self.FromDIP(wx.Size(500, 450)))


#---------------------------------------------------------------------------
# A "realistic" table with typed columns, using a custom attribute provider

class MyGridCellAttrProvider(wx.grid.GridCellAttrProvider):
    """Makes all odd rows appear grey."""

    def GetAttr(self, row, col, kind):
        # The caller takes over one reference to the returned attribute, this
        # is the one that each new, cloned or base class attribute comes with.
        attr = super().GetAttr(row, col, kind)
        if row % 2:
            if not attr:
                attr = wx.grid.GridCellAttr()
                attr.SetBackgroundColour(wx.LIGHT_GREY)
            elif not attr.HasBackgroundColour():
                original = attr
                attr = original.Clone()
                original.DecRef()
                attr.SetBackgroundColour(wx.LIGHT_GREY)
        return attr


COL_ID, COL_SUMMARY, COL_SEVERITY, COL_PRIORITY, COL_PLATFORM, COL_OPENED = range(6)

SEVERITIES = ["wishlist", "minor", "normal", "major", "critical"]


@dataclass
class Bug:
    id: int
    summary: str
    severity: str
    priority: int
    platform: str
    opened: bool


BUGS = [
    Bug(18, "foo doesn't work", "major", 1, "wxMSW", True),
    Bug(27, "bar crashes", "critical", 1, "all", False),
    Bug(45, "printing is slow", "minor", 3, "wxMSW", True),
    Bug(68, "Rectangle() fails", "normal", 1, "wxMSW", False),
]


class BugsGridTable(wx.grid.GridTableBase):
    HEADERS = ["Id", "Summary", "Severity", "Priority", "Platform", "Opened?"]

    TYPE_NAMES = {
        COL_ID: wx.grid.GRID_VALUE_NUMBER,
        COL_SUMMARY: wx.grid.GRID_VALUE_STRING + ":80",
        COL_SEVERITY: wx.grid.GRID_VALUE_STRING + ":80",
        COL_PRIORITY: wx.grid.GRID_VALUE_NUMBER,
        COL_PLATFORM: wx.grid.GRID_VALUE_CHOICE + ":all,MSW,GTK,other",
        COL_OPENED: wx.grid.GRID_VALUE_BOOL,
    }

    def GetNumberRows(self):
        return len(BUGS)

    def GetNumberCols(self):
        return len(self.HEADERS)

    def GetColLabelValue(self, col):
        return self.HEADERS[col]

    def GetTypeName(self, row, col):
        return self.TYPE_NAMES[col]

    def IsEmptyCell(self, row, col):
        return False

    def GetValue(self, row, col):
        bug = BUGS[row]
        if col == COL_ID:
            return str(bug.id)
        if col == COL_SUMMARY:
            return bug.summary
        if col == COL_SEVERITY:
            return bug.severity
        if col == COL_PRIORITY:
            return str(bug.priority)
        if col == COL_PLATFORM:
            return bug.platform
        return "1" if bug.opened else "0"

    def SetValue(self, row, col, value):
        bug = BUGS[row]
        if col == COL_SUMMARY:
            bug.summary = value
        elif col == COL_SEVERITY:
            if value not in SEVERITIES:
                wx.LogWarning(f"Invalid severity value '{value}'.")
                value = "normal"
            bug.severity = value
        elif col == COL_PLATFORM:
            bug.platform = value
        else:
            raise ValueError("unexpected column")

    def CanGetValueAs(self, row, col, typeName):
        if typeName == wx.grid.GRID_VALUE_STRING:
            return True
        if typeName == wx.grid.GRID_VALUE_BOOL:
            return col == COL_OPENED
        if typeName == wx.grid.GRID_VALUE_NUMBER:
            return col in (COL_ID, COL_PRIORITY, COL_SEVERITY)
        return False

    def CanSetValueAs(self, row, col, typeName):
        return self.CanGetValueAs(row, col, typeName)

    def GetValueAsLong(self, row, col):
        bug = BUGS[row]
        if col == COL_ID:
            return bug.id
        if col == COL_PRIORITY:
            return bug.priority
        if col == COL_SEVERITY:
            return SEVERITIES.index(bug.severity)
        raise ValueError("unexpected column")

    def GetValueAsBool(self, row, col):
        if col != COL_OPENED:
            raise ValueError("unexpected column")
        return BUGS[row].opened

    def SetValueAsLong(self, row, col, value):
        if col != COL_PRIORITY:
            raise ValueError("unexpected column")
        BUGS[row].priority = value

    def SetValueAsBool(self, row, col, value):
        if col != COL_OPENED:
            raise ValueError("unexpected column")
        BUGS[row].opened = value


class BugsGridFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Bugs table")
        grid = wx.grid.Grid(self)
        table = BugsGridTable()
        table.SetAttrProvider(MyGridCellAttrProvider())
        grid.SetTable(table, takeOwnership=True)

        attrRO = wx.grid.GridCellAttr()
        attrRO.SetReadOnly()
        attrRangeEditor = wx.grid.GridCellAttr()
        attrRangeEditor.SetEditor(wx.grid.GridCellNumberEditor(1, 5))
        attrCombo = wx.grid.GridCellAttr()
        attrCombo.SetEditor(wx.grid.GridCellChoiceEditor(SEVERITIES))

        grid.SetColAttr(COL_ID, attrRO)
        grid.SetColAttr(COL_PRIORITY, attrRangeEditor)
        grid.SetColAttr(COL_SEVERITY, attrCombo)

        grid.Fit()
        self.SetClientSize(grid.GetSize())


#---------------------------------------------------------------------------
# A grid used for the display of tabular data

class TabularGridTable(wx.grid.GridTableBase):
    LABELS = ["Name", "Extension", "Size", "Date"]

    FILES = [
        ("autoexec", "bat", 412, "2004-04-17"),
        ("boot", "ini", 604, "2006-05-27"),
        ("io", "sys", 40774, "1994-05-31"),
    ]

    def __init__(self):
        super().__init__()
        self.files = list(self.FILES)

    def GetNumberRows(self):
        return len(self.files)

    def GetNumberCols(self):
        return len(self.LABELS)

    def GetValue(self, row, col):
        value = self.files[row][col]
        if self.LABELS[col] == "Date":
            date = wx.DateTime()
            date.ParseISODate(value)
            return date.FormatDate()
        return str(value)

    def SetValue(self, row, col, value):
        raise NotImplementedError("shouldn't be called")

    def GetColLabelValue(self, col):
        # notice that the column parameter here always refers to the internal
        # column index, independently of its position on the screen
        return self.LABELS[col]

    def SetColLabelValue(self, col, label):
        raise NotImplementedError("shouldn't be called")

    def Sort(self, col, ascending):
        self.files = sorted(self.FILES, key=lambda file: file[col],
                            reverse=not ascending)


class ColIndexEntry(wx.TextCtrl):
    """Specialized text control for column indexes entry."""

    def __init__(self, parent):
        super().__init__(parent)
        # Accept digits only, there's no wx.TextValidator in wxPython
        self.Bind(wx.EVT_CHAR, self.OnChar)

    def OnChar(self, evt):
        key = evt.GetUnicodeKey()
        if (key == wx.WXK_NONE or key < wx.WXK_SPACE or key == wx.WXK_DELETE
                or ord("0") <= key <= ord("9")):
            evt.Skip()
        elif not wx.Validator.IsSilent():
            wx.Bell()

    def GetCol(self):
        """Return the column index or None, if it isn't valid."""
        value = self.GetValue()
        if value.isdecimal() and int(value) < len(TabularGridTable.LABELS):
            return int(value)
        self.SetFocus()
        return None

    def DoGetBestSize(self):
        size = super().DoGetBestSize()
        size.width = 3*self.GetCharWidth()
        return size


class TabularGridFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Tabular table")
        self.shouldUpdateRowOrder = False
        self.shouldUpdateColOrder = False

        panel = wx.Panel(self)

        # create and initialize the grid with the specified data
        self.table = TabularGridTable()
        self.grid = wx.grid.Grid(panel, style=wx.BORDER_STATIC | wx.WANTS_CHARS)
        self.grid.SetTable(self.table, takeOwnership=True,
                           selmode=wx.grid.Grid.GridSelectRows)
        self.grid.EnableDragRowMove()
        self.grid.EnableDragColMove()
        self.grid.UseNativeColHeader()
        self.grid.HideRowLabels()

        # add it and the other controls to the frame
        sizerStyles = wx.BoxSizer(wx.VERTICAL)
        self.chkUseNative = wx.CheckBox(panel, label="&Use native header")
        self.chkUseNative.SetValue(True)
        self.chkDrawNative = wx.CheckBox(panel, label="&Draw native column labels")
        self.chkShowRowLabels = wx.CheckBox(panel, label="Show &row labels")
        self.chkEnableRowMove = wx.CheckBox(panel, label="Allow row reordering")
        self.chkEnableRowMove.SetValue(True)
        self.chkEnableColMove = wx.CheckBox(panel, label="Allow column re&ordering")
        self.chkEnableColMove.SetValue(True)
        for checkBox in (self.chkUseNative, self.chkDrawNative, self.chkShowRowLabels,
                         self.chkEnableRowMove, self.chkEnableColMove):
            sizerStyles.Add(checkBox, wx.SizerFlags().Border())

        flagsHorz = wx.SizerFlags().Border(wx.LEFT | wx.RIGHT).Centre()

        sizerMoveCols = wx.BoxSizer(wx.HORIZONTAL)
        sizerMoveCols.Add(wx.StaticText(panel, label="&Move column"), flagsHorz)
        self.txtColIndex = ColIndexEntry(panel)
        sizerMoveCols.Add(self.txtColIndex, flagsHorz)
        sizerMoveCols.Add(wx.StaticText(panel, label="&to"), flagsHorz)
        self.txtColPos = ColIndexEntry(panel)
        sizerMoveCols.Add(self.txtColPos, flagsHorz)
        btnMove = wx.Button(panel, wx.ID_APPLY)
        sizerMoveCols.Add(btnMove, flagsHorz)

        sizerShowCols = wx.BoxSizer(wx.HORIZONTAL)
        sizerShowCols.Add(wx.StaticText(panel, label="Current order:"), flagsHorz)
        self.statOrder = wx.StaticText(panel, label="<<< default >>>")
        sizerShowCols.Add(self.statOrder, flagsHorz)
        btnReset = wx.Button(panel, wx.ID_RESET, "&Reset order")
        sizerShowCols.Add(btnReset)

        sizerShowHide = wx.BoxSizer(wx.HORIZONTAL)
        sizerShowHide.Add(wx.StaticText(panel, label="Show/hide column:"), flagsHorz)
        self.txtColShowHide = ColIndexEntry(panel)
        sizerShowHide.Add(self.txtColShowHide, flagsHorz)
        btnShow = wx.Button(panel, wx.ID_ADD, "&Show")
        sizerShowHide.Add(btnShow, flagsHorz)
        btnHide = wx.Button(panel, wx.ID_DELETE, "&Hide")
        sizerShowHide.Add(btnHide, flagsHorz)

        sizerColumns = wx.BoxSizer(wx.VERTICAL)
        sizerColumns.Add(sizerMoveCols, wx.SizerFlags().Expand().Border(wx.BOTTOM))
        sizerColumns.Add(sizerShowCols, wx.SizerFlags().Expand().Border(wx.TOP))
        sizerColumns.Add(sizerShowHide, wx.SizerFlags().Expand().Border(wx.TOP))

        sizerControls = wx.BoxSizer(wx.HORIZONTAL)
        sizerControls.Add(sizerStyles)
        sizerControls.AddSpacer(self.FromDIP(10))
        sizerControls.Add(sizerColumns, wx.SizerFlags(1).Expand().Border())

        sizerTop = wx.BoxSizer(wx.VERTICAL)
        sizerTop.Add(self.grid, wx.SizerFlags(1).Expand().Border())
        sizerTop.Add(sizerControls, wx.SizerFlags().Expand().Border())
        panel.SetSizer(sizerTop)

        self.Bind(wx.EVT_CHECKBOX, self.OnToggleUseNativeHeader, self.chkUseNative)
        self.Bind(wx.EVT_CHECKBOX, self.OnToggleDrawNativeLabels, self.chkDrawNative)
        self.Bind(wx.EVT_CHECKBOX, self.OnToggleShowRowLabels, self.chkShowRowLabels)
        self.Bind(wx.EVT_CHECKBOX, self.OnToggleRowMove, self.chkEnableRowMove)
        self.Bind(wx.EVT_CHECKBOX, self.OnToggleColMove, self.chkEnableColMove)
        self.Bind(wx.EVT_UPDATE_UI, self.OnUpdateDrawNativeLabelsUI, self.chkDrawNative)
        self.Bind(wx.EVT_BUTTON, self.OnMoveColumn, btnMove)
        self.Bind(wx.EVT_BUTTON, self.OnResetColumnOrder, btnReset)
        self.Bind(wx.EVT_BUTTON, self.OnShowColumn, btnShow)
        self.Bind(wx.EVT_BUTTON, self.OnHideColumn, btnHide)
        self.grid.Bind(wx.grid.EVT_GRID_COL_SORT, self.OnGridColSort)
        self.grid.Bind(wx.grid.EVT_GRID_ROW_MOVE, self.OnGridRowMove)
        self.grid.Bind(wx.grid.EVT_GRID_COL_MOVE, self.OnGridColMove)
        self.grid.Bind(wx.grid.EVT_GRID_COL_SIZE, self.OnGridColSize)
        self.Bind(wx.EVT_IDLE, self.OnIdle)

        self.SetClientSize(panel.GetBestSize())
        self.SetSizeHints(self.GetSize())

    def OnToggleUseNativeHeader(self, evt):
        self.grid.UseNativeColHeader(evt.IsChecked())

    def OnUpdateDrawNativeLabelsUI(self, evt):
        # we don't draw labels at all, native or otherwise, if we use the
        # native header control
        evt.Enable(not self.chkUseNative.GetValue())

    def OnToggleDrawNativeLabels(self, evt):
        self.grid.SetUseNativeColLabels(evt.IsChecked())

    def OnToggleShowRowLabels(self, evt):
        self.grid.SetRowLabelSize(wx.grid.GRID_AUTOSIZE if evt.IsChecked() else 0)

    def OnToggleRowMove(self, evt):
        self.grid.EnableDragRowMove(evt.IsChecked())

    def OnToggleColMove(self, evt):
        self.grid.EnableDragColMove(evt.IsChecked())

    def SetColumnSize(self, size):
        col = self.txtColShowHide.GetCol()
        if col is not None:
            self.grid.SetColSize(col, size)
            self.UpdateColOrderAndVisibility()

    def OnShowColumn(self, evt):
        self.SetColumnSize(wx.grid.GRID_AUTOSIZE)

    def OnHideColumn(self, evt):
        self.SetColumnSize(0)

    def OnMoveColumn(self, evt):
        col = self.txtColIndex.GetCol()
        pos = self.txtColPos.GetCol()
        if col is None or pos is None:
            return
        self.grid.SetColPos(col, pos)
        self.UpdateColOrderAndVisibility()

    def OnResetColumnOrder(self, evt):
        self.grid.ResetColPos()
        self.UpdateColOrderAndVisibility()

    def OnGridColSort(self, evt):
        col = evt.GetCol()
        self.table.Sort(col, not (self.grid.IsSortingBy(col)
                                  and self.grid.IsSortOrderAscending()))

    def OnGridRowMove(self, evt):
        # can't update it yet as the order hasn't been changed, so do it a bit
        # later
        self.shouldUpdateRowOrder = True
        evt.Skip()

    def OnGridColMove(self, evt):
        # same as above
        self.shouldUpdateColOrder = True
        evt.Skip()

    def OnGridColSize(self, evt):
        # we only catch this event to react to the user showing or hiding this
        # column using the header control menu and not because we're interested
        # in column resizing
        self.UpdateColOrderAndVisibility()
        evt.Skip()

    def OnIdle(self, evt):
        if self.shouldUpdateColOrder:
            self.shouldUpdateColOrder = False
            self.UpdateColOrderAndVisibility()
        if self.shouldUpdateRowOrder:
            self.shouldUpdateRowOrder = False
            self.UpdateRowOrderAndVisibility()
        evt.Skip()

    def ShowOrder(self, indexes, getSize):
        # show the hidden ones in brackets
        self.statOrder.SetLabel("".join(f"{n} " if getSize(n) else f"[{n}] "
                                        for n in indexes))

    def UpdateColOrderAndVisibility(self):
        self.ShowOrder([self.grid.GetColAt(pos) for pos in range(self.grid.GetNumberCols())],
                       self.grid.GetColSize)

    def UpdateRowOrderAndVisibility(self):
        self.ShowOrder([self.grid.GetRowAt(pos) for pos in range(self.grid.GetNumberRows())],
                       self.grid.GetRowSize)


#---------------------------------------------------------------------------

if __name__ == "__main__":
    app = wx.App()
    frame = GridFrame()
    frame.Show()
    app.MainLoop()
