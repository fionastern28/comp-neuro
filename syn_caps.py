def apply_syn_caps(sim, cfg):
    '''
    Total-conductance cap per shared synapse.
    cfg.synCaps = {pop: {synMechLabel: G_uS}}. Requires oneSynPerNetcon=False
    so each label is ONE synapse per cell. Call after sim.create(), before simulate().
    '''
    caps = getattr(cfg, 'synCaps', {})
    record = {}
    for cell in sim.net.cells:
        pop = cell.tags.get('pop')
        if pop not in caps:
            continue
        budgets = caps[pop]
        syns = {label: {} for label in budgets}      # label -> {hname: (syn, n_fibers)}
        for conn in cell.conns:
            label = conn.get('synMech')
            if label not in syns:
                continue
            syn = conn['hObj'].syn()
            name = syn.hname()
            s, n = syns[label].get(name, (syn, 0))
            syns[label][name] = (s, n + 1)
        record[cell.gid] = {'pop': pop}
        for label, found in syns.items():
            if not found:
                continue
            if len(found) > 1:
                print(f"WARNING cell {cell.gid} ({pop}): {len(found)} '{label}' synapses -- "
                      f"sharing failed; check oneSynPerNetcon")
            for syn, n in found.values():
                if not hasattr(syn, 'gmax'):
                    raise AttributeError(f"'{label}' synapse has no gmax")
                syn.gmax = budgets[label]                 # the whole budget, no /N
            record[cell.gid][label] = {'n_synapses': len(found),
                                       'n_fibers': sum(n for _, n in found.values()),
                                       'gmax': budgets[label]}
    sim.simData['synCaps'] = record
    return record


### BELOW is for per synapse cap
"""def apply_syn_caps(sim, cfg):
    '''
    Per-cell conductance budget for each population listed in cfg.synCaps,
    split across that cell's synapses of each receptor type (all sources).
    Call after sim.create(), before sim.simulate().
    '''
    caps  = getattr(cfg, 'synCaps', {})
    split = getattr(cfg, 'synCapSplit', 'equal')
    record = {}

    for cell in sim.net.cells:
        pop = cell.tags.get('pop')
        if pop not in caps:
            continue
        budgets = caps[pop]

        # group this cell's synapses by mod type, from every presynaptic source
        groups = {mod: [] for mod in budgets}
        for conn in cell.conns:
            syn = conn['hObj'].syn()
            mod = syn.hname().split('[')[0]
            if mod in groups:
                groups[mod].append((syn, conn['weight']))

        record[cell.gid] = {'pop': pop}
        for mod, syns in groups.items():
            N = len(syns)
            if N == 0:
                continue
            if not hasattr(syns[0][0], 'gmax'):
                raise AttributeError(f"{mod} has no 'gmax' -- add it to {mod}.mod and recompile")
            wsum = sum(w for _, w in syns)
            for syn, w in syns:
                share = 1.0 / N if split == 'equal' else w / wsum
                syn.gmax = budgets[mod] * share
            record[cell.gid][mod] = {'N': N, 'gmax': [s.gmax for s, _ in syns]}

    sim.simData['synCaps'] = record
    return record"""