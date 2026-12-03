'''NiceGUI application entry point for the Binary32 Floating-Point Machine.

Reads HOST, PORT, APP_RELOAD, and APP_SHOW from the environment when started.
'''
import os

from nicegui import ui

# separate views into 3 different tab for each requirement
from views.convert_tab import convert_tab
from views.rounding_tab import rounding_tab
from views.arithmetic_tab import arithmetic_tab

@ui.page('/') # location of base
def index():
    '''Render the root page header and three-tab IEEE 754 workspace.'''
    ui.page_title("CSARCH2 Case Study 2")
    with ui.header().classes('items-center'):
        ui.label("Binary32 Floating-Point Machine").classes('text-xl font-bold')
        ui.space() # literal space between items
        ui.label('IEEE 754 binary32').classes('text-sm')

    with ui.column().classes('w-full max-w-5xl mx-auto p-4'):
        with ui.tabs().classes('w-full') as tabs:
            ui.tab('convert', label="1. Decimal to IEEE 754 single-precision")
            ui.tab('rounding', label='2 · Rounding')
            ui.tab('arithmetic', label='3 · Add / Multiply')
        with ui.tab_panels(tabs, value='convert').classes('w-full'):
            with ui.tab_panel('convert'):
                convert_tab()
            with ui.tab_panel('rounding'):
                rounding_tab()
            with ui.tab_panel('arithmetic'):
                arithmetic_tab()

# Run application, local host by default
# Include '__mp_main__' so NiceGUI/Uvicorn multiprocessing reload workers boot properly.
if __name__ in {'__main__', '__mp_main__'}:
    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', '8080'))
    reload = os.environ.get('APP_RELOAD', 'false').lower() == 'true'
    show = os.environ.get('APP_SHOW', 'false').lower() == 'true'
    ui.run(
        title='Binary32 Floating-Point Machine',
        host=host,
        port=port,
        reload=reload,
        show=show,
    )
