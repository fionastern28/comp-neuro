'''
Contains duration, dt, recording settings, tunable parameters
such as synaptic weights
'''

from netpyne import specs

cfg = specs.SimConfig()

cfg.hParams = {'celsius': 36, 'v_init': -60}
cfg.vrest = cfg.hParams['v_init']
cfg.duration = 5000

cfg.recordStep = 0.025#25#0.025
cfg.dt = 0.025

# ---------------------------------------------------------------------------
# PRIMARY AFFERENT (Ab) POISSON DRIVE
# These are swept by fi_curve_cn.py to build the F-I curve.
# ---------------------------------------------------------------------------
cfg.inputRate = 10.0    # Hz, mean rate of EACH Ab afferent
cfg.numAb     = 4      # number of independent Ab afferents
cfg.spktSeed  = 1703    # base RNG seed (cell i uses spktSeed + i); None = random
cfg.abInputMode = 'physiological'  # 'physiological' = SAI/SAII rate curves (default, normal runs);
                                    # 'poisson' = homogeneous rate-controlled drive (set by poisson_sweep.py)
 

EX_SCALE = 0.055 #0.195 #0.23       #  Ab -> Ex synaptic weights
IN_SCALE = 1     #  Ab -> IN synaptic weights
PV_PKC_SCALE = 0.0251 #0.0257 #0.022#0.024 #0.03  #  PV -> PKC synaptic weights

SYN_CAP_EX = 0.29       # nA, max allowed inward (excitatory) AMPA+NMDA current on PV cells
SYN_CAP_IN = 0.042      # nA, max allowed inward (excitatory) AMPA+NMDA current on PV cells
SYN_CAP_PV = 0.013
SYN_CAP_DYN = 0.052


C_NK1_SCALE = 1.46 * .6 #1.46 *.6 
C_DYN_SCALE = .0014
AB_DYN_SCALE = 1
C_SOM_SCALE = 1.45
DYN_SOM_SCALE = 16

DYN_NK1_SCALE = 55
SOM_NK1_SCALE = 7
# SYNAPTIC WEIGHT

## new c -> PKC connection weights
cfg.C_PKC_AMPA = 0.00067115 * 3 # 0.00067115 * 3 = 0.00201345
cfg.C_PKC_NMDA = 0.000407345 * 3 # 0.000407345 * 3 = 0.001222035

cfg.Ab_EX_AMPA = 0.0221559 * EX_SCALE        #0.005871 # = 0.0221559 *.265
cfg.Ab_EX_NMDA = 0.015     * EX_SCALE            #0.003975 # = 0.015 * .265
cfg.Ab_IN_AMPA = 0.00208312 * IN_SCALE       # 0.00208312 * .5 = 0.00104156
cfg.Ab_IN_NMDA = 0.0098189  * IN_SCALE       # 0.0098189  * .5 = 0.00490945

cfg.PV_GABA = 0.29416  * PV_PKC_SCALE # 0.29416 * 0.024 = 0.00705984
cfg.PV_GLY =  0.011521 * PV_PKC_SCALE  # 0.011521 * 0.024 = 0.000276504  

cfg.C_NK1_AMPA = 0.00009    * C_NK1_SCALE 
cfg.C_NK1_NMDA = 8.7447e-05 * C_NK1_SCALE 
cfg.C_NK1_NK1 = 3.2414e-08  * C_NK1_SCALE

cfg.Ab_DYN_AMPA = 0.00208312 * AB_DYN_SCALE

#NEW
cfg.C_DYN_AMPA = 0.184135 * C_DYN_SCALE

cfg.C_SOM_AMPA = 0.00067115 * C_SOM_SCALE
cfg.C_SOM_NMDA = 0.000407345 * C_SOM_SCALE

cfg.DYN_SOM_GABA = 4.50e-05 * DYN_SOM_SCALE        
cfg.DYN_SOM_GLY = 4.50e-05 * DYN_SOM_SCALE

cfg.PKC_AMPA = 0.0021
cfg.PKC_NMDA = 0.00315

cfg.DYN_NK1_GABA = 6.3720e-06 * DYN_NK1_SCALE
cfg.DYN_NK1_GLY = 2.3608e-06 * DYN_NK1_SCALE

cfg.SOM_NK1_AMPA = 8.82981e-06 * SOM_NK1_SCALE   
cfg.SOM_NK1_NMDA = 2.6699e-05 *SOM_NK1_SCALE 
cfg.SOM_NK1_NK1 = 9.2715e-07 * SOM_NK1_SCALE 



# IMPOSES LIMIT ON SYNAPTIC CURRENT
cfg.excCapEX = SYN_CAP_EX  # nA, max allowed inward (excitatory) AMPA+NMDA current on PV cells
cfg.excCapIN = SYN_CAP_IN  # nA, max allowed inward (excitatory) AMPA+NMDA current on PV cells

cfg.excCapPV  = 1e9 #SYN_CAP_PV
cfg.excCapDYN = SYN_CAP_DYN

# IMPOSES LIMIT ON INDIVIDUAL SYNPATIC CONDUCTANCES
# postsynaptic pop -> source prefix -> mod -> total cap per neuron (umho)

cfg.synCaps = {
    'PV':  {'Ab':    {'AMPA_DynSyn': 0.000161, 'NMDA_DynSyn': .0069}},
  #  'PV':  {'Ab':    {'AMPA_DynSyn': 0.007 * .5, 'NMDA_DynSyn': .3 * 1.5}}, THIS IS THE SYNAPTIC CAP WHEN ALSO HAVE TOTAL CURRENT CAP
   # 'PKC': {'Ab':    {'AMPA_DynSyn': 0.006, 'NMDA_DynSyn': 0.006},
     #       'C_PEP': {'AMPA_DynSyn': 0.006, 'NMDA_DynSyn': 0.006}},
    #'SOM': {'C_PEP': {'AMPA_DynSyn': 0.006, 'NMDA_DynSyn': 0.006}},
    #'DYN': {'Ab':    {'AMPA_DynSyn': .00105},
    #        'C_PEP': {'AMPA_DynSyn': .00095}},   # DYN gets no NMDA connections in netParams
}

cfg.recordTraces['exc_itotal'] = {'sec':'soma', 'loc':0.5, 'pointp':'ExcCap', 'var':'itotal'}
cfg.recordTraces['exc_icorrect'] = {'sec':'soma', 'loc':0.5, 'pointp':'ExcCap', 'var':'icorrect'}
#cfg.recordTraces['i_NMDA'] = {'sec':'soma', 'loc':0.5, 'synMech':'NMDA', 'var':'i'}
cfg.recordTraces['g_AMPA'] = {'sec': 'soma', 'loc': 0.5, 'synMech': 'AMPA', 'var': 'g'}
cfg.recordTraces['g_NMDA'] = {'sec': 'soma', 'loc': 0.5, 'synMech': 'NMDA', 'var': 'g'}
cfg.recordTraces['g_NK13'] = {'sec': 'soma', 'loc': 0.5, 'synMech': 'NK13', 'var': 'g'}

cfg.recordTraces['v_soma'] = {'sec': 'soma', 'loc': 0.5, 'var': 'v'}
#cfg.recordTraces['cai_dend'] = {'sec': 'soma', 'loc': 0.5, 'var': 'cai'}
#simConfig.recordTraces['v_dend']   = {'sec': 'dend', 'loc': 0.5, 'var': 'v'}
#cfg.recordTraces['mCAN']     = {'sec': 'soma', 'loc': 0.5, 'mech': 'iCaAN', 'var': 'm'}



cfg.simLabel = f"Circuit_Trial"
cfg.saveFolder = 'data'
cfg.savePickle = False
cfg.saveJson = True
cfg.saveDataInclude = ['simData', 'simConfig', 'netParams', 'net']


# Analysis and Plotting 
cells = [x for x in range(0, 36, 1)]
cfg.analysis['plotRaster'] = {'include': ['all'], 'timeRange': [0, cfg.duration],'orderInverse': True, 'saveFig': True, 'showFig': True} 
#cfg.analysis['plotConn'] = {'includePre': ['all'], 'includePost': ['all'], 'feature': 'weight','logPlot': True, 'saveFig': True, 'showFig': True}
# cfg.analysis['plotSpikeHist'] = {'include': ['eachPop'], 'timeRange': [0,cfg.duration], 'spikeHistBin': 5, 'saveFig': True, 'showFig': False}
#cfg.analysis['plotSpikeStats'] = {'include': ['eachPop'], 'timeRange': [0,cfg.duration], 'saveFig': True, 'showFig': False}
cfg.analysis['plotTraces'] = {'include': [16], 'timeRange': [0, cfg.duration], 'saveFig': True, 'showFig': False}
#cfg.analysis['plot2Dnet'] = True 