'''Tab 1: decimal to binary32'''        
from __future__ import annotations

from nicegui import ui

from fp32.processor import convert
from views.common import binary32_card, error, mode_from_label, mode_select, steps_card

# Preset inputs covering normal, subnormal, overflow, -0, inf, qNaN, and sNaN cases.
EXAMPLES = ['0.1', '-118.625', '1e-40', '3.5e38', '1e39', '-0', 'inf', 'nan', 'snan']


def convert_tab() -> None:
    '''Build Tab 1 UI for decimal-to-binary32 conversion and step traces.'''
    with ui.column().classes('w-full gap-4'):
        ui.label('Convert a decimal number to IEEE 754 binary32. '
                 'Accepts scientific notation (1.5e-3), inf, -inf, nan and snan.').classes('text-grey-8')
        with ui.row().classes('w-full items-end gap-4'):
            value = ui.input('Decimal value', placeholder='e.g. 0.1').classes('grow')
            mode = mode_select()
            ui.button('Convert', on_click=lambda: run())
        with ui.row().classes('items-center gap-1'):
            ui.label('Examples:').classes('text-grey-7')
            for example in EXAMPLES:
                ui.button(example, on_click=lambda e=example: use(e)).props('flat dense no-caps')
        out = ui.column().classes('w-full gap-4')

        def use(example: str) -> None:
            '''Populate the input field with a preset example and convert it immediately.'''
            value.set_value(example)
            run()

        def run() -> None:
            '''Validate input, convert to binary32, and render the result card and trace.'''
            out.clear()
            try:
                result = convert(value.value or '', mode_from_label(mode.value))
            except ValueError as exc:
                error(str(exc))
                return
            with out:
                binary32_card(result, 'binary32 result')
                steps_card(result.steps)

        value.on('keydown.enter', run)
