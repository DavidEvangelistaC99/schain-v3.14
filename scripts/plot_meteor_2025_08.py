#!/usr/bin/env python
 
import os
import sys
import uuid

from schainpy.controller import Project
from os.path import join
#w ->0
#nd ->1
#sd ->2
#nu ->3

  
#dpath = '/home/cportilla/Minotaur/2025_08/Meteors/main_radar/rawdata'
dpath = '/media/cportilla/HDD/mnt/share-2/Meteors/main_radar/rawdata'

desc = "MLT experiment "
filename = "schain.xml"
startDate ='2025/08/25'
endDate = '2025/08/25'
startTime = '12:00:00'
endTime = '23:59:59'


dpath =dpath
#figpath = "/media/cportilla/HDD/Meteors/08_25_Channel0_TEST"
figpath = '/media/cportilla/HDD/DAVID-OP/DATA-3/Meteors/Aug_2025/25_Aug_2025'

fig_path = figpath
db_range = ['25', '60']
tiempo = ['7.0', '8.0']
altura2 = [70+187.5, 120+187.5]
velocity = ['-80', '80']
period = 60

channels = '0,1,2,3'
profiles = '(0, 799)'

controllerObj = Project()
controllerObj.setup(id='191', name='MLT meteors', description=desc)

readUnitConfObj1 = controllerObj.addReadUnit(datatype='Voltage',
                                            path=dpath, 
                                            startDate=startDate,
                                            endDate=endDate,
                                            startTime=startTime,
                                            endTime=endTime,
                                            online=0,
                                            walk=1,
                                            expLabel='',
                                            delay=5,
                                            getByBlock=1)

#---------------------------------------voltage---------------------------------------


voltage = controllerObj.addProcUnit(datatype='Voltage', inputId=readUnitConfObj1.getId())

opObj11 = voltage.addOperation(name='selectChannels')
opObj11.addParameter(name='channelList', value=[0], format='list')

#opObj11 = voltage.addOperation(name='selectChannels')
#opObj11.addParameter(name='channelList', value=channels, format='int')

# opObj11 = voltage.addOperation(
#     name='ProfileSelector', optype='other')
# opObj11.addParameter(name='profileRangeList',
#                     value=profiles, format='intlist')


'''opObj11 = voltage.addOperation(name='selectHeights')
opObj11.addParameter(name='minHei', value=20, format='float')
opObj11.addParameter(name='maxHei', value=110, format='float')'''

#code = '[[1,0,0,1,0,0,0,0,0,1,1,1,0,1,1,0,0,1,0,1,1,0,0,0,1,0,0,1,1,0,1,0,1,1,1,1,0,1,0,1,0,1,1,1,0,0,0,0,0,0,1,0,0,1,0,1,0,0,0,0,0,0,1,0,1,1,0,0,1,1,1,0,0,0,1,0,1,1,0,0,1,1,1,0,0,0,1,0]]'
code = [[1, 1, -1, 1, 1, -1, 1, -1, -1, 1, -1, -1, -1, 1, -1, -1, -1, 1, -1, -1, -1, 1, 1, 1, 1, -1, -1, -1]]

opObj11 = voltage.addOperation(name='Decoder', optype='other')
opObj11.addParameter(name='code', value=code)
opObj11.addParameter(name='nCode', value='1', format='int')
opObj11.addParameter(name='nBaud', value='28', format='int')


procUnitConfObj1 = controllerObj.addProcUnit(datatype='SpectraProc', inputId=voltage.getId())
procUnitConfObj1.addParameter(name='nProfiles', value='800', format='int')
procUnitConfObj1.addParameter(name='nFFTPoints', value='800', format='int')
#procUnitConfObj1.addParameter(name='pairsList', value='(0,1),(1,2),(0,2),(4,5),(4,6),(5,6)')
# procUnitConfObj1.addParameter(name='pairsList', value='(4,5),(4,6),(5,6)')
#procUnitConfObj1.addParameter(name='pairsList', value='(0,1),(1,2),(0,2),(1,3)')

# Plot
'''
opObj10 = procUnitConfObj1.addOperation(name='RTIPlot') 
opObj10.addParameter(name='ymin', value=70, format='float')
opObj10.addParameter(name='ymax', value=110,format='float')
opObj10.addParameter(name='wintitle', value=desc, format='str')
opObj10.addParameter(name='zmin', value=15, format='int')
opObj10.addParameter(name='zmax', value=35, format='int')
opObj10.addParameter(name='height', value=5)
opObj10.addParameter(name='width', value=20)
opObj10.addParameter(name='throttle', value=300, format='int')
opObj10.addParameter(name='showprofile', value='1', format='int')
opObj10.addParameter(name='save', value=fig_path, format='str')       

'''

opObj11 = procUnitConfObj1.addOperation(name='IncohInt')
opObj11.addParameter(name='n', value='60', format='float')



opObj112 = procUnitConfObj1.addOperation(name='QtSpectraPlot') 
opObj112.addParameter(name='wintitle', value=desc, format='str')
opObj112.addParameter(name='zmin', value=15, format='int')
opObj112.addParameter(name='zmax', value=35, format='int')
opObj112.addParameter(name='xaxis', value='velocity', format='str')
opObj112.addParameter(name='showprofile', value=1, format='int')
opObj112.addParameter(name='save', value=fig_path, format='str')     


# HDF5
'''dataList = ['utctime','data_spc']
metadataList = ['nIncohInt','nCohInt','heightList','timeZone','normFactor']

writer = procUnitConfObj1.addOperation(name='HDFWriter')
writer.addParameter(name='path', value=fig_path)
writer.addParameter(name='blocksPerFile', value=1000)
writer.addParameter(name='dataList', value=dataList, format='list')
writer.addParameter(name='metadataList', value=metadataList, format='list')'''
    
controllerObj.start()
