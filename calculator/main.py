
from pkg.calculator import Calculator
import sys
if len(sys.argv) > 1:
    expr = sys.argv[1]
    calc = Calculator()
    result = calc.evaluate(expr)
    print(result)



