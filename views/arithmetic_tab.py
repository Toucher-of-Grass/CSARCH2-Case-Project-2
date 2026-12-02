'''Tab 3: binary32 addition/multiplication with step-by-step'''
from __future__ import annotations
from nicegui import ui


def arithmetic_tab() -> None:
    with ui.column().classes('w-full gap-4'):
        ui.label('Operands are decimal numbers (inf, nan and snan allowed) or raw hex such as 0x3F800000 '
                 '(exactly 8 hex digits).').classes('text-grey-8')
        
