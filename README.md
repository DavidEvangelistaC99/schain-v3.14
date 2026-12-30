# Signal Chain

Signal Chain is a radar data processing library wich includes modules to read,
and write different files formats, besides modules to process and visualize the
data.

## Dependencies

- <mark> GCC (gcc 13.3.0  and gfortran 9.5.0)</mark>
- Python.h (python-dev or python-devel)
- Python-TK (python-tk)
- HDF5 libraries (libhdf5-dev)

## Installation

### From source

First, ensure that you have the above-listed dependencies installed, then <mark>clone
the repository</mark> and follow next steps:

```
conda create -n meteors python=3.6
conda activate meteors
pip install pip==21.3.1
pip install "setuptools<60"
pip install numpy==1.19.5
pip install -e .
```

Next:

```
pip install "click<8.2"
pip install zmq
pip install scipy
pip install digital_rf==2.6.7
pip install matplotlib
pip install pyqtgraph
conda install -c conda-forge pyqt=5
```

## Example
Here you can find an script to read Voltage data (.r), applies coherent integration, spectra processing, incoherent integration and plot self-spectra, RTI & Noise:

```python
#!/usr/bin/env python
'''
Created on Jun 2, 2026

@author: A. Castro
'''
import os
import sys
 
from schainpy.controller import Project


'''
Script para procesar graficos RTI y espectro del experimento de meteoroso
oblicuo y perpendicular del mes de abril del 2026.
'''

## change for your minotuaro path 
#path = r'/home/soporte/minotauro/2025_08/Meteors/main_radar/rawdata'
path = '/media/cportilla/HDD/mnt/share-3/Meteors/main_radar/rawdata'
save_path = '/media/cportilla/HDD/DAVID-OP/DATA-3/Meteors/Apr_2026/21_April_2026'
 
code = '[[1,1,-1,1,1,-1,1,-1,-1,1,-1,-1,-1,1,-1,-1,-1,1,-1,-1,-1,1,1,1,1,-1,-1,-1]]' ## code for experiment 

 
nCohInt = 1
### inicial 2,80
if __name__ == '__main__':
 
     
    desc = "MLT 2025 experiment "
    filename = "schain.xml"
    startDate ='2026/04/21'
    endDate = '2026/04/21' ## day for plot 
 
    startTime = '01:00:00' ## time for plotting
    endTime = '03:00:20'   ##
 
    db_range = ['25', '60']

    exp = 'MST'
    if exp == 'MST':
 
        #channels = '0,1,2,3,4,5,6'
        channels = '0,1,2' ### check the manual, 0 1 2 belong to quarter RX , and 4 5 6 for modules RX
 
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
    
    voltage = controllerObj.addProcUnit(
        datatype='Voltage', inputId=readUnitConfObj1.getId())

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
    #opObj11.addParameter(name='xmin', value=tiempo[0], format='float')
    #opObj11.addParameter(name='xmax', value=tiempo[1], format='float')
    opObj11.addParameter(name='xrange', value=0.08333333333333333, format='float')  # 5 min (5/60)
    #opObj11.addParameter(name='throttle', value=590, format='float')    
    opObj11.addParameter(name='ymin', value=80, format='int')     ## for meteors 80 - 110 km 
    opObj11.addParameter(name='ymax', value=100, format='int')
    opObj11.addParameter(name='zmin', value=db_range[0], format='int')
    opObj11.addParameter(name='zmax', value=db_range[1], format='int')
    #opObj11.addParameter(name='time', value=590, format='int')
    opObj11.addParameter(name='showprofile', value='1', format='int')
    opObj11.addParameter(name='save', value=save_path, format='str')

    controllerObj.start()
    
    
    
    del controllerObj
```

