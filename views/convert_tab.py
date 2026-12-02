'''Tab 1: decimal to binary32'''
from __future__ import annotations
from nicegui import ui

EXAMPLES = ['0.1', '-118.625']

def convert_tab() -> None:
	with ui.column().classes('w-full gap-4'):
		 ui.label('Convert a decimal number to IEEE 754 binary32. '
                 'Accepts scientific notation (1.5e-3), inf, -inf, nan and snan.').classes('text-grey-8')
        
