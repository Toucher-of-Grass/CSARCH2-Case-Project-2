from nicegui import ui

# Page title
ui.label('My First NiceGUI Application').classes('text-2xl font-bold')

# Text
ui.label('Welcome to NiceGUI!')

# Input field
name = ui.input(label='Enter your name')

# Button
def greet():
    ui.notify(f'Hello, {name.value}!')

ui.button('Submit', on_click=greet)

# Run application, local host by default
ui.run()
