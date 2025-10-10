import sys
import json
from form_blocks import form_blocks
from util import flatten


def trivial_dce_pass(func):
    """
    TODO:
    1. Remove instructions from func that are never used as arguments to any other instruction.
    2. Return a bool indicating whether anything changed.
    """
    instrs = func["instrs"]
    used_vars = set()

    # Collect all variable names that are *used* somewhere.
    for instr in instrs:
        for arg in instr.get("args", []):
            used_vars.add(arg)

    # Also include any return arguments.
    for instr in instrs:
        if instr["op"] == "ret":
            for arg in instr.get("args", []):
                used_vars.add(arg)

    new_instrs = []
    changed = False

    # Keep only those instructions whose dest is used.
    for instr in instrs:
        dest = instr.get("dest")
        if dest is None or dest in used_vars:
            new_instrs.append(instr)
        else:
            changed = True  # We removed something

    func["instrs"] = new_instrs
    return changed



def drop_killed_local(block):
    """
    TODO:
    1. Delete instructions in a single block whose result is unused before the next assignment. 
    2. Return a bool indicating whether anything changed.
    """
    changed = False
    new_block = []
    last_def = {} # var -> index of last definition

    # Iterate over instructions in reverse to see which are actually needed.
    live = set()
    for instr in reversed(block):
        dest = instr.get("dest")
        args = instr.get("args", [])

        # If the instruction defines something never used (not live), and has a dest → drop it.
        if dest and dest not in live:
            # If instruction has side effects (print, call, store, etc.), keep it.
            if instr["op"] in {"print", "call", "store"}:
                new_block.append(instr)
            else:
                changed = True
                continue
        else:
            new_block.append(instr)

        # Add all arguments as live
        live.update(args)

        # Once we move past this, its dest is now dead (since this was the latest definition)
        if dest:
            if dest in live:
                live.remove(dest)

    block[:] = reversed(new_block)
    return changed


def drop_killed_pass(func):
    """Drop killed functions from *all* blocks. Return a bool indicating
    whether anything changed.
    """
    blocks = list(form_blocks(func['instrs']))
    changed = False
    for block in blocks:
        changed |= drop_killed_local(block)
    func['instrs'] = flatten(blocks)
    return changed


def trivial_dce_plus(func):
    while trivial_dce_pass(func) or drop_killed_pass(func):
        pass




def localopt():
    modify_func = trivial_dce_plus
    # Apply the change to all the functions in the input program.
    bril = json.load(sys.stdin)
    for func in bril['functions']:
        modify_func(func)
    json.dump(bril, sys.stdout, indent=2, sort_keys=True)


if __name__ == '__main__':
    localopt()
