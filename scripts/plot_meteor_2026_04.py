#!/usr/bin/env python

import os
import sys
from schainpy.controller import Project

'''
Oblique and perpendicular Meteors experiment, April 2026
'''

path = '/media/cportilla/HDD/mnt/share-3/Meteors/main_radar/rawdata'
save_path = '/media/cportilla/HDD/DAVID-OP/DATA-3/Meteors/Apr_2026/21_April_2026'

#Code for experiment 
code = '[[1,1,-1,1,1,-1,1,-1,-1,1,-1,-1,-1,1,-1,-1,-1,1,-1,-1,-1,1,1,1,1,-1,-1,-1]]' 

#nCohInt
nCohInt = 1


desc = "MLT 2025 experiment "
filename = "schain.xml"
startDate ='2026/04/21'
endDate = '2026/04/21'
startTime = '01:00:00'
endTime = '03:00:20'

db_range = ['25', '60']
exp = 'MST'

if exp == 'MST':
    channels = '0,1,2'
    profiles = '(0, 799)'


controllerObj = Project()
controllerObj.setup(id='191', name='MLT meteors', description=desc)

readUnitConfObj1 = controllerObj.addReadUnit(datatype='Voltage',
                                            path=path,
                                            startDate=startDate,
                                            endDate=endDate,
                                            startTime=startTime,
                                            endTime=endTime,
                                            online=0,
                                            walk=1,
                                            expLabel='',
                                            delay=5,
                                            getByBlock=0)

voltage = controllerObj.addProcUnit(datatype='Voltage', inputId=readUnitConfObj1.getId())

opObj11 = voltage.addOperation(name='selectChannels')
opObj11.addParameter(name='channelList', value=channels, format='int')

opObj11 = voltage.addOperation(name='Decoder', optype='other')
opObj11.addParameter(name='code', value=code, format='floatlist')
opObj11.addParameter(name='nCode', value='1', format='int')
opObj11.addParameter(name='nBaud', value='28', format='int')

opObj11 = voltage.addOperation(name='selectHeights')
opObj11.addParameter(name='minHei', value=70, format='float')
opObj11.addParameter(name='maxHei', value=120, format='float')

CohInt = voltage.addOperation(name='CohInt', optype='other')
CohInt.addParameter(name='n', value=nCohInt, format='int')

procUnitConfObj1SPC = controllerObj.addProcUnit(datatype='Spectra', inputId=voltage.getId())
procUnitConfObj1SPC.addParameter(name='nFFTPoints', value='800', format='int')
procUnitConfObj1SPC.addParameter(name='nProfiles', value='800', format='int')

opObj11 = procUnitConfObj1SPC.addOperation(name='RTIPlot', optype='other')
opObj11.addParameter(name='id', value='10', format='int')
opObj11.addParameter(name='wintitle', value='MLT DW', format='str')
opObj11.addParameter(name='xrange', value=0.08333, format='float')
opObj11.addParameter(name='ymin', value=80, format='int')
opObj11.addParameter(name='ymax', value=100, format='int')
opObj11.addParameter(name='zmin', value=db_range[0], format='int')
opObj11.addParameter(name='zmax', value=db_range[1], format='int')
opObj11.addParameter(name='showprofile', value='1', format='int')
opObj11.addParameter(name='save', value=save_path, format='str')

controllerObj.start()