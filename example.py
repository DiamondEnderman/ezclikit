from src.ezclikit import CliEngine, Command, CommandList, command

#------------------------------------------------------------------------

#The actual engine itself, these are instantiated in case multiple engines are needed
example_engine = CliEngine(package_name="Example of implementation")

#------------------------------------------------------------------------

#This is a command created with a decorator
#NOTE this is the primary way commands are intended to be created
@example_engine.command
def add_numbers(a: int, b:int) -> int:
    """
    Adds two numbers together <- This line will count as the summary for the function

    This docstring will be parsed and fully displayed when the "help add_numbers" command is ran
    """
    return a + b
    #arguments and returns are type validated by pydantic
    #returns will be printed to the CLI

@command(engine=example_engine) 
#This is another way to use the decorator.
#This factory is mainly designed for when dynamic assignment of commands to engines is needed
def subtract_numbers(a: int, b: int) -> int:
    """
    Subtracts second arg given from the first arg
    """
    return a - b

#------------------------------------------------------------------------

def _multiply_numbers(a: int, b: int) -> int:
    return a * b

#This is an example of an instantiated command
multiply_command = Command(
    name = "multiply numbers", #This will automatically be formatted to kebab case. "multiply_numbers" works too
    documentation = "If something different is given, the summary will be completely separate from the docs", #Can be different
    summary = "Multiplies two numbers together.",
    callback = _multiply_numbers #Lambdas are not currently supported
)

#if a command is instantiated it must manually be registered to the engine
example_engine.commands.register(command=multiply_command)

#------------------------------------------------------------------------

#You can subclass command if you want to be able to separate commands by types,
#subclasses of commands will still register, however only the functionality listed in the base Command class
#will be actually used.

#But you can use this idea to group code together and automatically pack certain data into
#command class fields.

#------------------------------------------------------------------------

#if you want, you can manually create command lists that you can register commands to
example_list = CommandList()

def _divide_numbers(a: int, b: int) -> float:
    if b == 0:
        raise ValueError("Cannot divide by 0")
    return round(number=a/b, ndigits=2)

divide_command = Command(
    name = "divide-numbers",
    documentation = "Divides the first argument given, by the second argument given, and rounds it to the nearest hundredth",
    summary = "Divides numbers. Use help divide-numbers for more information.",
    callback = _divide_numbers
)

example_list.register(command=divide_command)

#You can also provide a python list of commands as an argument for CommandList
#on instantiation.

#You can then merge this list into the engines command list, or provide it as an
#argument to the engine to automatically pack it into the engine.

example_engine.commands.merge(other=example_list)

#------------------------------------------------------------------------

#You can now simply run the engine like so
example_engine.run()