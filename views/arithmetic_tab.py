'''Tab 3: binary32 addition/multiplication with step-by-step'''
from __future__ import annotations

from nicegui import ui

from fp32.arithmetic import compute
from views.common import binary32_card, error, mode_from_label, mode_select, steps_card


def arithmetic_tab() -> None:
    '''Build Tab 3 UI for binary32 addition and multiplication.'''
    with ui.column().classes('w-full gap-4'):
        ui.label('Operands are decimal numbers (inf, nan and snan allowed) or raw hex such as 0x3F800000 '
                 '(exactly 8 hex digits).').classes('text-grey-8')
        with ui.row().classes('w-full items-end gap-4'):
            a_input = ui.input('Operand A', placeholder='e.g. 0.1 or 0x3DCCCCCD').classes('grow')
            operation = ui.toggle(['Add', 'Multiply'], value='Add')
            b_input = ui.input('Operand B', placeholder='e.g. 0.2').classes('grow')
        with ui.row().classes('w-full items-end gap-4'):
            mode = mode_select()
            ui.button('Compute', on_click=lambda: run())
        out = ui.column().classes('w-full gap-4')

        def run() -> None:
            '''Parse operands, compute addition or multiplication, and render cards and trace.'''
            out.clear()
            try:
                result = compute('add' if operation.value == 'Add' else 'mul',
                                 a_input.value or '', b_input.value or '', mode_from_label(mode.value))
            except ValueError as exc:
                error(str(exc))
                return
            with out:
                with ui.row().classes('w-full gap-4 items-stretch'):
                    binary32_card(result.a, 'Operand A')
                    binary32_card(result.b, 'Operand B')
                with ui.row().classes('w-full'):
                    binary32_card(result.result, 'Result')
                steps_card(result.steps)

        # Allow submitting the operation from either operand field with Enter.
        a_input.on('keydown.enter', run)
        b_input.on('keydown.enter', run)
