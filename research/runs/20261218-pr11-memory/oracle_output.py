from test_evaluator import EvaluatorTests
def extra_output(p):
    op = p["blocks"][-1]["ops"][-1]
    op["output"] = {"space":"unique","offset":"23c00","size":4,"def":op["id"]}
r = EvaluatorTests().changed("loop", extra_output, {0:0x2000,1:0})
print(r.status, r.path_outcome)
