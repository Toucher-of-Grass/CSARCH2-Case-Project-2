'''Tab 2: rounding with trunc, round-up, round-down, round-to-nearest-even'''
from __future__ import annotations

from nicegui import ui

from fp32.rounding import round_number
from views.common import error, key_value_rows, steps_card

# Quasar/NiceGUI table column definitions matching RoundingRow dataclass attributes.
COLUMNS = [
    {'name': 'method', 'label': 'Method', 'field': 'method', 'align': 'left'},
    {'name': 'result', 'label': 'Result', 'field': 'result', 'align': 'left'},
    {'name': 'rule', 'label': 'Rule applied', 'field': 'rule', 'align': 'left'},
]


def rounding_tab() -> None:
    '''Build Tab 2 UI for positional rounding in decimal or binary.'''
    with ui.column().classes('w-full gap-4'):
        ui.label('Round a number to n digits (decimal) or n bits (binary) AFTER the point. '
                 'n counts only the digits to the right of the radix point.').classes('text-grey-8')
        with ui.row().classes('w-full items-end gap-4'):
            value = ui.input('Number', placeholder='e.g. 0.1101101').classes('grow')
            base = ui.toggle(['Decimal', 'Binary'], value='Binary')
            digits = ui.number('n (digits/bits kept after the point)', value=4, min=0, max=200,
                               step=1, precision=0).classes('w-64')
            ui.button('Round', on_click=lambda: run())
        out = ui.column().classes('w-full gap-4')

        def run() -> None:
            '''Validate inputs, run all four rounding methods, and render table and steps.'''
            out.clear()
            try:
                if digits.value is None:
                    raise ValueError('Enter how many digits/bits to keep after the point.')
                result = round_number(value.value or '', 2 if base.value == 'Binary' else 10,
                                      int(digits.value))
            except ValueError as exc:
                error(str(exc))
                return
            with out:
                with ui.card().classes('w-full'):
                    ui.label('Kept | discarded').classes('text-lg font-bold')
                    key_value_rows([
                        ('Split', result.shown_input),
                        ('Kept part', result.kept_text),
                        ('Discarded digits', result.discarded_text or '(none)'),
                        ('Remainder (in units of the last kept place)', result.remainder),
                    ])
                # Convert RoundingRow dataclasses to dicts keyed by COLUMNS field names.
                ui.table(columns=COLUMNS, rows=[row.__dict__ for row in result.rows],
                         row_key='method').classes('w-full').props('flat bordered')
                steps_card(result.steps)

        value.on('keydown.enter', run)
