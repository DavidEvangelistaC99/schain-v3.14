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
conda create -n schain-proc python=3.6
conda activate schain-proc
pip install pip==21.3.1
pip install "setuptools<60"
pip install numpy==1.19.5
pip install -e .
```

Alternative:

```
python setup.py develop
```

Next:

```
pip install "click<8.2"
pip install zmq
pip install matplotlib
pip install scipy
pip install digital_rf==2.6.7
pip install mysql-connector-python
pip install pandas
conda install -c conda-forge cartopy=0.18.0
```

## Example
Here you can find an script to read Voltage data (.r), applies coherent integration, spectra processing, incoherent integration and plot self-spectra, RTI & Noise:

```python
#!/usr/bin/env python

from schainpy.controller import Project

prj = Project()

read_unit = prj.addReadUnit(datatype='Voltage',
                            path='/path/to/pdata/',
                            startDate='2026/01/01',
                            endDate='2026/01/01',
                            startTime='00:00:00',
                            endTime='23:59:59',
                            delay=0,
                            online=0,
                            getByBlock=0,
                            walk=1)

proc_unit_1 = prj.addProcUnit(datatype='VoltageProc', inputId=read_unit.getId())

op1 = proc_unit_1.addOperation(name='selectHeights')
op1.addParameter(name='minHei', value='50.0', format='float')
op1.addParameter(name='maxHei', value='200.0', format='float')

op1 = proc_unit_1.addOperation(name='CohInt', optype='other')
op1.addParameter(name='n', value=4, format='int')

proc_unit_2 = prj.addProcUnit(datatype='SpectraProc', inputId=proc_unit_1.getId())
proc_unit_2.addParameter(name='nProfiles', value='20', format='int')
proc_unit_2.addParameter(name='nFFTPoints', value='20', format='int')

op2 = proc_unit_2.addOperation(name='nIncohInt')
op2.addParameter(name='n', value='45', format='float')

op2 = proc_unit_2.addOperation(name='SpectraPlot')
op2.addParameter(name='wintitle', value='SpectraPlot', format='str')
op2.addParameter(name='save', value=plots, format='str')

op2 = proc_unit_2.addOperation(name='RTIPlot')
op2.addParameter(name='wintitle', value='RTIPlot', format='str')
op2.addParameter(name='save', value=plots, format='str')

op2 = proc_unit_2.addOperation(name='NoisePlot')
op2.addParameter(name='wintitle', value='NoisePlot')
op2.addParameter(name='save', value=plots)

prj.start()

```


Here you can find an script to read Spectra data (.pdata), remove dc and plot
self-spectra & RTI:

```python
#!/usr/bin/python

from schainpy.controller import Project

prj = Project()

read_unit = prj.addReadUnit(
    datatype='Spectra',
    path='/path/to/pdata/',
    startDate='2026/01/01',
    endDate='2026/01/01',
    startTime='00:00:00',
    endTime='23:59:59',
    online=0,
    walk=0
    )

proc_unit = prj.addProcUnit(
    datatype='Spectra',
    inputId=read_unit.getId()
    )

op = proc_unit.addOperation(name='selectChannels')
op.addParameter(name='channelList', value='0,1')

op = proc_unit.addOperation(name='selectHeights')
op.addParameter(name='minHei', value='80')
op.addParameter(name='maxHei', value='200')

op = proc_unit.addOperation(name='removeDC')

op = proc_unit.addOperation(name='SpectraPlot')
op.addParameter(name='wintitle', value='Spectra', format='str')

op = proc_unit.addOperation(name='RTIPlot')
op.addParameter(name='wintitle', value='RTI', format='str')

prj.start()

```
