"""The round goes on at the result screen, once, and the board can still correct it."""
import json
from brain import Brain
b = Brain(json.load(open("config.json", encoding="utf-8")))
for before, after in (((1, 1), (1, 2)), ((1, 6), (2, 1)), ((2, 5), (3, 1)), ((3, 3), (3, 4)), ((3, 5), (3, 5))):
    b.node, b.moved_on = before, False
    b.on_result(None); assert b.node == after, (before, b.node)
    b.on_result(None); assert b.node == after, "counted twice"
print("round ok")
