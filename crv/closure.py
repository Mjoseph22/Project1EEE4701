"""Target remaining reachable holes after 2,000 random cycles.

Measured seed-1 improvement left only exact reset occupancy/request holes.
Targeting those finite setup states avoids waiting for rare coincident resets.
Other seeds/parameters may also need occupancy/request or data/burst closure.
All requests go through the same driver, independent monitor and scoreboard.
"""
import ast
from crv.fifo_txn import data_patterns


async def close_holes(env, cov, width, depth):
    start = cov.cycle
    before = cov.holes()
    mask = (1 << width) - 1

    async def occupancy(n):
        while env.model.count > n:
            await env.cycle(rd=1)
        while env.model.count < n:
            await env.cycle(wr=1, data=(cov.cycle * 37) & mask)

    def controls(op):
        return int(op in ('write', 'simul')), int(op in ('read', 'simul'))

    for key in list(cov.holes().get('fifo.occ_op', [])):
        n, op = ast.literal_eval(key)
        await occupancy(n)
        w, r = controls(op)
        await env.cycle(w, r, (cov.cycle * 19) & mask)
    patterns = data_patterns(width)
    patterns['other'] = next((i for i in range(min(1 << width, 20)) if i not in patterns.values()), 0)
    for key in list(cov.holes().get('fifo.data_op', [])):
        data, op = ast.literal_eval(key)
        await occupancy(1)
        w, r = controls(op)
        await env.cycle(w, r, patterns[data])
    for key in list(cov.holes().get('fifo.burst', [])):
        op, length = ast.literal_eval(key)
        await env.cycle()
        w, r = controls(op)
        for _ in range({'1': 1, '2-3': 2, '4+': 4}[length]):
            await env.cycle(w, r, mask)
        await env.cycle()
    for key in list(cov.holes().get('fifo.reset_cross', [])):
        n, op = ast.literal_eval(key)
        await occupancy(n)
        w, r = controls(op)
        await env.cycle(w, r, mask, rst=1)
        cov.checkpoint(cov.cycle)
    # Complete a post-reset traversal if wrap evidence is still missing.
    if cov.holes().get('fifo.lifecycle'):
        await occupancy(0)
        await occupancy(depth)
        await occupancy(0)
    if cov.holes().get('fifo.wrap'):
        await occupancy(0)
        for _ in range(2 * depth):
            await env.cycle(wr=1, data=(cov.cycle * 13) & mask)
            await env.cycle(rd=1)
    cov.close_burst(None)
    cov.checkpoint(cov.cycle)
    return {'start_cycle': start, 'end_cycle': cov.cycle,
            'cycles': cov.cycle - start, 'holes_before': before, 'holes_after': cov.holes()}
