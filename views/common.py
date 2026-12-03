# Widgets from within all tabs (arithmetic, convert, rounding)
# Display only: no floating-point logic here
from __future__ import annotations

from nicegui import ui

from fp32.processor import MODE_LABELS, Binary32

MODE_OPTIONS = list(MODE_LABELS.values())
_LABEL_TO_MODE = {label: mode for mode, label in MODE_LABELS.items()}


def mode_from_label(label: str) -> str:
    return _LABEL_TO_MODE[label]


def mode_select() -> ui.select:
    return ui.select(MODE_OPTIONS, value=MODE_OPTIONS[0], label='Rounding mode').classes('w-72')


def copy_button(text: str) -> None:
    async def copy() -> None:
        await ui.clipboard.write(text)
        ui.notify('Copied', type='positive', timeout=800)

    ui.button(icon='content_copy', on_click=copy).props('flat dense round size=sm')


def mono(text: str) -> ui.label:
    return ui.label(text).classes('font-mono break-all select-text')


def key_value_rows(rows: list[tuple[str, str]], copyable: tuple[str, ...] = ()) -> None:
    with ui.grid(columns='auto 1fr').classes('gap-x-4 gap-y-1 items-center w-full'):
        for key, value in rows:
            ui.label(key).classes('text-grey-7')
            with ui.row().classes('items-center gap-1 no-wrap'):
                mono(value)
                if key in copyable:
                    copy_button(value)


def bit_fields(result: Binary32) -> None:
    '''Colour-coded sign | exponent | fraction display.'''
    parts = (
        ('sign', f'{result.sign:b}', 'red'),
        ('exponent (8)', f'{result.exponent:08b}', 'blue'),
        ('fraction (23)', f'{result.fraction:023b}', 'green'),
    )
    with ui.row().classes('items-end gap-2'):
        for title, bits, color in parts:
            with ui.column().classes('items-center gap-0'):
                ui.label(bits).classes(f'font-mono text-lg px-2 py-1 rounded bg-{color}-100 text-{color}-900')
                ui.label(title).classes('text-xs text-grey-7')


def binary32_card(result: Binary32, title: str) -> None:
    with ui.card().classes('grow'):
        ui.label(title).classes('text-lg font-bold')
        bit_fields(result)
        key_value_rows([
            ('Class', result.klass),
            ('Binary', result.binary),
            ('Hex', result.hex),
            ('Decimal (exact)', result.decimal),
        ], copyable=('Binary', 'Hex', 'Decimal (exact)'))


def steps_card(steps: list[str], title: str = 'Step-by-step solution') -> None:
    with ui.card().classes('w-full'):
        ui.label(title).classes('text-lg font-bold')
        number = 0
        for step in steps:
            if step.startswith('—'):
                ui.label(step).classes('font-bold mt-2')
                continue
            number += 1
            ui.label(f'{number}. {step}').classes('font-mono text-sm whitespace-pre-wrap break-words')


def error(message: str) -> None:
    ui.notify(message, type='negative', multi_line=True)
