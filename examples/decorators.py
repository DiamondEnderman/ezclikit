from ezclikit import CliEngine, command

#Creates the engine instance
example_engine = CliEngine(package_name="Simplified Example")

#Register normal python functions as commands using the 'CliEngine.command' decorator method
@example_engine.command
def add(a: int, b: int) -> int:
    """
    Adds two numbers together and returns the result

    In-CLI documentation will be done via docstrings, the first line should always be a summary.
    """
    return a + b

#You can also register using a module level command decorator
@command(engine=example_engine)
def subtract(a: int, b: int) -> int:
    """
    Subtracts the second number from the first number and returns the result
    """
    return a - b

#Runs the engine
example_engine.run()


#NOTE
#This is the primary, and intended usage method for the package.