def apply_syn_caps(sim, cfg):
    '''
    Per postsynaptic population: one total conductance cap per presynaptic
    source (e.g. Ab, C) per receptor type, divided equally across the fibers
    from that source that connect to the neuron.
    Source = connParams label prefix (e.g. 'C_PEP_AMPA->PKC' -> 'C_PEP').
    Call after sim.create(), before sim.simulate().
    '''
    allCaps = getattr(cfg, 'synCaps', {})       # {pop: {source: {mod: total}}}
    record = {}

    for cell in sim.net.cells:
        pop = cell.tags.get('pop')
        if pop not in allCaps:
            continue
        caps = allCaps[pop]                     # {source: {mod: total}} for this neuron type
        prefixes = sorted(caps, key=len, reverse=True)   # longest prefix matches first

        # collect this cell's synapses by (source, mod)
        groups = {}
        for conn in cell.conns:
            label = conn.get('label', '')
            src = next((s for s in prefixes if label.startswith(s)), None)
            if src is None:
                continue
            syn = conn['hObj'].syn()
            mod = syn.hname().split('[')[0]
            if mod in caps[src]:
                groups.setdefault((src, mod), []).append(syn)

        record[cell.gid] = {'pop': pop}
        for (src, mod), syns in groups.items():
            N = len(syns)                       # number of fibers from this source
            if not hasattr(syns[0], 'gmax'):
                raise AttributeError(f"{mod} has no 'gmax' -- add it to {mod}.mod and recompile")
            per_fiber = caps[src][mod] / N
            for syn in syns:
                syn.gmax = per_fiber
            record[cell.gid][f'{src}|{mod}'] = {'N': N, 'gmax_each': per_fiber}

    sim.simData['synCaps'] = record
    return record