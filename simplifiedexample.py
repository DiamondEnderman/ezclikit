from src.ezclikit import CliEngine

#Create the engine instance
example_engine = CliEngine(package_name="Simplified Example")

#register normal python functions as commands using the 'CliEngine.command' decorator method
@example_engine.command
def add(a: int , b: int) -> int:
    """
    Adds two numbers together

    In-CLI documentation will be done via docstrings, the first line should always be a summary.
    """
    return a + b

#run the engine
example_engine.run()