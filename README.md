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
git clone (url) (name)
git fetch origin
git switch --track origin/meteors
```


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
Here you can find an script to read Voltage data (.r) for Meteors processing. Applies decodification, coherent integration, spectra processing and RTI plot:

```python
#!/usr/bin/env python

from schainpy.controller import Project

'''
Oblique and perpendicular Meteors experiment, April 2026
'''

#Code for experiment 
code = '[[1,1,-1,1,1,-1,1,-1,-1,1,-1,-1,-1,1,-1,-1,-1,1,-1,-1,-1,1,1,1,1,-1,-1,-1]]' 

prj = Project()

read_unit = prj.addReadUnit(datatype='Voltage',
                            path='/path/to/data/',
                            startDate='2026/01/01',
                            endDate='2026/01/01',
                            startTime='00:00:00',
                            endTime='23:59:59',
                            online=0,
                            walk=1,
                            expLabel='',
                            delay=5,
                            getByBlock=0)

proc_unit_1 = prj.addProcUnit(datatype='Voltage', inputId=read_unit.getId())

op1 = proc_unit_1.addOperation(name='selectChannels')
op1.addParameter(name='channelList', value='0,1,2', format='int')

op1 = proc_unit_1.addOperation(name='Decoder', optype='other')
op1.addParameter(name='code', value=code, format='floatlist')
op1.addParameter(name='nCode', value='1', format='int')
op1.addParameter(name='nBaud', value='28', format='int')

op1 = proc_unit_1.addOperation(name='selectHeights')
op1.addParameter(name='minHei', value=70, format='float')
op1.addParameter(name='maxHei', value=120, format='float')

op1 = proc_unit_1.addOperation(name='CohInt', optype='other')
op1.addParameter(name='n', value=1, format='int')

proc_unit_2 = prj.addProcUnit(datatype='Spectra', inputId=proc_unit_1.getId())
proc_unit_2.addParameter(name='nFFTPoints', value='800', format='int')
proc_unit_2.addParameter(name='nProfiles', value='800', format='int')

op2 = procUnitConfObj1SPC.addOperation(name='RTIPlot', optype='other')
op2.addParameter(name='wintitle', value='MLT DW', format='str')
op2.addParameter(name='save', value=save_path, format='str')

controllerObj.start()
```

