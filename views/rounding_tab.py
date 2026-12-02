'''Tab 2: rounding with trunc, round-up, round-down, round-to-nearest-even'''
from __future__ import annotations
from nicegui import ui


def rounding_tab() -> None:
    with ui.column().classes('w-full gap-4'):
        ui.label('Round a number to n digits (decimal) or n bits (binary) AFTER the point. '
                 'n counts only the digits to the right of the radix point.').classes('text-grey-8')