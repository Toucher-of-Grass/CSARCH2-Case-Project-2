'''Tab 1: decimal to binary32'''        
from __future__ import annotations

from nicegui import ui

from fp32.processor import convert
from views.common import binary32_card, error, mode_from_label, mode_select, steps_card

EXAMPLES = ['0.1', '-118.625', '1e-40', '3.5e38', '1e39', '-0', 'inf', 'nan', 'snan']


def convert_tab() -> None:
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
            value.set_value(example)
            run()

        def run() -> None:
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
