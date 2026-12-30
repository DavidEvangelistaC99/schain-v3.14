# Copyright (c) 2012-2025 Jicamarca Radio Observatory
# All rights reserved.
#
# Distributed under the terms of the BSD 3-clause license.
"""Base class to create plot operations using Pyqtgraph library

"""


import os
import sys
import zmq
import time
import numpy
import datetime
import matplotlib
import pyqtgraph as pg
import matplotlib.pyplot as plt

from functools import wraps
from PyQt5 import QtGui

from threading import Thread
from collections import deque
from schainpy.utils import log
from pyqtgraph.Qt import QtWidgets
from schainpy.model.data.jrodata import PlotterData
from schainpy.model.proc.jroproc_base import ProcessingUnit, Operation, MPDecorator




def pgpause(interval):
    QtWidgets.QApplication.processEvents()
    time.sleep(interval)


class TimeAxisQt(pg.AxisItem):
    def __init__(self, *args, getDateTime=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.getDateTime = getDateTime  # función externa para convertir x a datetime

    def tickStrings(self, values, scale, spacing):
        if self.getDateTime is None:
 
            return [str(v) for v in values]
        #print([self.getDateTime(v).strftime('%H:%M') for v in values])
        return [self.getDateTime(v).strftime('%H:%M') for v in values]


class Throttle(object):
    '''
    Decorator that prevents a function from being called more than once every
    time period.
    To create a function that cannot be called more than once a minute, but
    will sleep until it can be called:
    @Throttle(minutes=1)
    def foo():
      pass

    for i in range(10):
      foo()
      print "This function has run %s times." % i
    '''

    def __init__(self, seconds=0, minutes=0, hours=0):
        self.throttle_period = datetime.timedelta(
            seconds=seconds, minutes=minutes, hours=hours
        )

        self.time_of_last_call = datetime.datetime.min

    def __call__(self, fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            coerce = kwargs.pop('coerce', None)
            if coerce:
                self.time_of_last_call = datetime.datetime.now()
                return fn(*args, **kwargs)
            else:
                now = datetime.datetime.now()
                time_since_last_call = now - self.time_of_last_call
                time_left = self.throttle_period - time_since_last_call

                if time_left > datetime.timedelta(seconds=0):
                    return

            self.time_of_last_call = datetime.datetime.now()
            return fn(*args, **kwargs)

        return wrapper



def apply_throttle(value):

    @Throttle(seconds=value)
    def fnThrottled(fn):
        fn()

    return fnThrottled


@MPDecorator

class PlotQt(Operation):

    """
    Base class for Schain plotting operations

    This class should never be use directtly you must subclass a new operation,
    children classes must be defined as follow:
    --------------------------------------------
    ExamplePlot(Plot):

        CODE = 'code'
        colormap = 'jet'
        plot_type = 'pcolor' # options are ('pcolor', 'pcolorbuffer', 'scatter', 'scatterbuffer')

        def setup(self):
            pass

        def plot(self):
            pass
    --------------------------------------------
    Modify 3/07/2025: Implemented with PyqtGraph 
    for improve real-time plot data by A. Castro
    """
    CODE = 'Figure'
    colormap = 'jet'
    bgcolor = 'white'
    buffering = True
    __missing = 1E30

    dpi=70



    __attrs__ = ['show', 'save', 'ymin', 'ymax', 'zmin', 'zmax', 'title',
                 'showprofile']
    
    def __init__(self):
        Operation.__init__(self)

        self.isConfig = False
        self.isPlotConfig = False
        self.save_time = 0
        self.sender_time = 0
        self.data = None
        self.firsttime = True
        self.sender_queue = deque(maxlen=10)
        self.plots_adjust = {'left': 0.125, 'right': 0.9, 'bottom': 0.15, 'top': 0.9, 'wspace': 0.2, 'hspace': 0.2}
        
        

    
    def __fmtTime(self, x, pos):
        '''
        '''

        return '{}'.format(self.getDateTime(x).strftime('%H:%M'))
    

    def __setup(self, **kwargs):
        '''
        Initialize variables
        '''

        self.figures = []
        self.axes = []
        self.cb_axes = []
        self.localtime = kwargs.pop('localtime', True)
        self.show = kwargs.get('show', True)
        self.save = kwargs.get('save', False)
        self.save_period = kwargs.get('save_period', 0)
        self.colormap = kwargs.get('colormap', self.colormap)
        self.colormap_coh = kwargs.get('colormap_coh', 'jet')
        self.colormap_phase = kwargs.get('colormap_phase', 'RdBu_r')
        self.colormaps = kwargs.get('colormaps', None)
        self.bgcolor = kwargs.get('bgcolor', self.bgcolor)
        self.showprofile = kwargs.get('showprofile', False)
        self.title = kwargs.get('wintitle', self.CODE.upper())
        self.cb_label = kwargs.get('cb_label', None)
        self.cb_labels = kwargs.get('cb_labels', None)
        self.labels = kwargs.get('labels', None)
        self.xaxis = kwargs.get('xaxis', 'frequency')
        self.zmin = kwargs.get('zmin', None)
        self.zmax = kwargs.get('zmax', None)
        self.zlimits = kwargs.get('zlimits', None)
        self.xmin = kwargs.get('xmin', None)
        self.xmax = kwargs.get('xmax', None)
        self.xrange = kwargs.get('xrange', 12)
        self.xscale = kwargs.get('xscale', None)
        self.ymin = kwargs.get('ymin', None)
        self.ymax = kwargs.get('ymax', None)
        self.yscale = kwargs.get('yscale', None)
        self.xlabel = kwargs.get('xlabel', None)
        self.attr_time = kwargs.get('attr_time', 'utctime')
        self.attr_data = kwargs.get('attr_data', 'data_param')
        self.decimation = kwargs.get('decimation', None)
        self.oneFigure = kwargs.get('oneFigure', True)
        self.width = kwargs.get('width', None)
        self.height = kwargs.get('height', None)
        self.colorbar = kwargs.get('colorbar', True)
        self.factors = kwargs.get('factors', [1, 1, 1, 1, 1, 1, 1, 1])
        self.channels = kwargs.get('channels', None)
        self.titles = kwargs.get('titles', [])
        self.polar = False
        self.type = kwargs.get('type', 'iq')
        self.grid = kwargs.get('grid', False)
        self.pause = kwargs.get('pause', False)
        self.save_code = kwargs.get('save_code', self.CODE)
        self.throttle = kwargs.get('throttle', 0)
        self.exp_code = kwargs.get('exp_code', None)
        self.server = kwargs.get('server', False)
        self.sender_period = kwargs.get('sender_period', 60)
        self.tag = kwargs.get('tag', '')
        self.height_index = kwargs.get('height_index', None)
        self.__throttle_plot = apply_throttle(self.throttle)
        code = self.attr_data if self.attr_data else self.CODE
        self.data = PlotterData(self.CODE, self.exp_code, self.localtime)
        
        if self.server:
            if not self.server.startswith('tcp://'):
                self.server = 'tcp://{}'.format(self.server)
            log.success(
                'Sending to server: {}'.format(self.server),
                self.name
            )

        if isinstance(self.attr_data, str):
            self.attr_data = [self.attr_data]

    def setup(self):
        '''
        This method should be implemented in the child class, the following
        attributes should be set:

        self.nrows: number of rows
        self.ncols: number of cols
        self.nplots: number of plots (channels or pairs)
        self.ylabel: label for Y axes
        self.titles: list of axes title 

        '''
        raise NotImplementedError
    
    def __fmtTime(self, x, pos):
        '''
        '''

        return '{}'.format(self.getDateTime(x).strftime('%H:%M'))
    
    def __setup_plot(self):
        '''
        Common setup for all figures, here figures and axes are created
        '''

        self.setup()

        self.time_label = 'LT' if self.localtime else 'UTC' 

        if self.width is None:
            self.width = 16

        self.figures = []
        self.axes = []
        self.cb_axes = []
        self.pf_axes = []
        self.cmaps = []

        size = '15%' if self.ncols == 1 else '30%'
        pad = '4%' if self.ncols == 1 else '8%'


    
        if self.oneFigure:

            self.app = QtWidgets.QApplication.instance()

            if self.app is None:
                self.app = QtWidgets.QApplication(sys.argv)

            self.window = QtWidgets.QMainWindow()
            self.window.setWindowTitle(str(self.title))
            self.window.setStyleSheet("background-color: white;")

            if self.height is None:
                self.height = 4.5* self.nrows + 1 
                self.height = int(self.height)   
            

            self.window.resize(self.width*self.dpi, self.height*self.dpi)
            
            subplots = QtWidgets.QWidget()
            subplots.setStyleSheet("background-color: white;")

            self.window.setCentralWidget(subplots)
            layout = QtWidgets.QVBoxLayout(subplots)

            #Añadimos el window
            self.figures.append(self.window)
            
            
            grid = pg.GraphicsLayoutWidget()
            grid.setBackground('w')#color
            layout.addWidget(grid)
            
            row = 0
            
                            
            for _ in range(self.nrows):
                col = 0
                for _ in range(self.ncols):

                    if (len(self.axes)==self.nplots):
                        break

                    sub = grid.addPlot(row=row,col=col,title="")
                    sub.setAspectLocked(False) 

                    sub.getAxis('left').setPen('k')
                    sub.getAxis('bottom').setPen('k')
                    sub.getAxis('left').setTextPen('k')
                    sub.getAxis('bottom').setTextPen('k')
             

                    # Acceder a los ejes
                    axis = sub.getAxis('bottom')  # o 'left', 'right', 'top'

                    # Cambiar el tamaño de fuente
                    
                    font = QtGui.QFont("Arial", 8)
                    # font.setPointSize(8)
                    axis.setTickFont(font)

                    sub.firsttime = True
                    sub.index = 0
                    sub.press = None


                    if self.showprofile:
                        col = col +1 
                        profile = grid.addPlot(row=row,col=col)

                        profile.getAxis('left').setPen('k')
                        profile.getAxis('bottom').setPen('k')
                        profile.getAxis('left').setTextPen('k')
                        profile.getAxis('bottom').setTextPen('k')
                
                        profile.setMaximumWidth(70)
                        profile.setAspectLocked(False)
                        self.pf_axes.append(profile)


                    if self.colorbar:
                        col = col + 1 
                        cbar = grid.addViewBox(row=row,col=col)

                        # cbar.getAxis('left').setPen('k')
                        # cbar.getAxis('bottom').setPen('k')
                        # cbar.getAxis('left').setTextPen('k')
                        # cbar.getAxis('bottom').setTextPen('k')
                
                        cbar.setMaximumWidth(70)
                        cbar.setAspectLocked(False)
                        self.cb_axes.append(cbar)

                    self.axes.append(sub)

                    col = col + 1
                
                row = row + 1




        else:
            
            if self.height is None:
                self.height = 9 
            
            for n in range(self.nplots):
                window = QtWidgets.QMainWindow()
                window.setStyleSheet("background-color: white;")

                window.resize(self.width*self.dpi, self.height*self.dpi)

     
                #Añadimos la porcion de imagen

                subplot = QtWidgets.Qwidget()
                subplot.setStyleSheet("background-color: white;")

                window.setCentralWidget(subplots)
                layout = QtWidgets.QVBoxLayout(subplots)
                grid = pg.GraphicsLayoutWidget()
                grid.setBackground('w')#color
                layout.addWidget(grid)         

                sub = grid.addPlot(row=0,col=0,title="")   
                sub.setAspectLocked(False) 

                sub.getAxis('left').setPen('k')
                sub.getAxis('bottom').setPen('k')
                sub.getAxis('left').setTextPen('k')
                sub.getAxis('bottom').setTextPen('k') 

                # Acceder a los ejes
                axis = sub.getAxis('bottom')  # o 'left', 'right', 'top'

                # Cambiar el tamaño de fuente
                
                font = QtGui.QFont("Arial", 8)
                # font.setPointSize(8)
                axis.setTickFont(font)

                sub.firsttime = True
                sub.index = 0
                sub.press = None

 


                self.figures.append(window)
                self.axes.append(sub)

        for n in range(self.nrows):
            if self.colormaps is not None:
                mpl_cmap = plt.get_cmap(self.colormaps[n])
            else:
                mpl_cmap = plt.get_cmap(self.colormap)

            # Obtener colores como lista de (pos, color) para usar en pyqtgraph
            lut = mpl_cmap(numpy.linspace(0, 1, 256))[:, :3] * 255  # Solo RGB
            lut = lut.astype(numpy.uint8)

            # Crear ColorMap de pyqtgraph
            cmap_pg = pg.ColorMap(pos=numpy.linspace(0, 1, 256), color=lut)

            # Guardar
            self.cmaps.append(cmap_pg)




    def __add_axes(self,ax,size='30%',pad='8%'):

        '''
        Add new axes to the given figure
        '''

        raise NotImplementedError("Not implemented Add Axes on PyQt yet. Use Matplotlib instead.")


    def fill_gaps(self, x_buffer, y_buffer, z_buffer):
        '''
        Create a masked array for missing data
        '''
        if x_buffer.shape[0] < 2:
            return x_buffer, y_buffer, z_buffer

        deltas = x_buffer[1:] - x_buffer[0:-1]
        x_median = numpy.median(deltas)

        index = numpy.where(deltas > 5 * x_median)

        if len(index[0]) != 0:
            z_buffer[::, index[0], ::] = self.__missing
            z_buffer = numpy.ma.masked_inside(z_buffer,
                                              0.99 * self.__missing,
                                              1.01 * self.__missing)

        return x_buffer, y_buffer, z_buffer


    def decimate(self):

        # dx = int(len(self.x)/self.__MAXNUMX) + 1
        dy = int(len(self.y) / self.decimation) + 1

        # x = self.x[::dx]
        x = self.x
        y = self.y[::dy]
        z = self.z[::, ::, ::dy]

        return x, y, z
    
    def __todecimate(self,value):
        

        x = value//10

        if x == 0:
            return 0
        else:
            return x*10
    def format(self):
        '''
        Set min and max values, labels, ticks and titles
        '''

        for n, ax in enumerate(self.axes):
            if ax.firsttime:
                if self.xaxis != 'time':
                    xmin = self.xmin
                    xmax = self.xmax
                else:
                    xmin = self.tmin
                    xmax = self.tmin + self.xrange*60*60
                 

                    axis = TimeAxisQt(orientation='bottom',getDateTime=self.getDateTime)
                    axis.setPen('k')         # Cambia el color de la línea del eje (por ejemplo, negro)
                    axis.setTextPen('k')     # Cambia el color de los números del eje (ticks)
                    ax.setAxisItems({'bottom': axis})
                    ax.getAxis('bottom').enableAutoSIPrefix(False)


                ymin = self.ymin if self.ymin is not None else numpy.nanmin(self.y[numpy.isfinite(self.y)])
                ymax = self.ymax if self.ymax is not None else numpy.nanmax(self.y[numpy.isfinite(self.y)]) 

                #Falta implementar el color

                if self.xscale or self.yscale:

                    raise NotImplementedError("Aun no ha sido implementado el metodo xscale.")

                if self.xlabel is not None:
                    ax.setLabel('bottom', text=self.xlabel)
                
                if self.ylabel is not None:
                    ax.setLabel('left', text=self.ylabel)

                if self.showprofile:
              
                    self.pf_axes[n].setYRange(ymin, ymax)                     # Equivalente a set_ylim
                    self.pf_axes[n].setXRange(self.zmin, self.zmax)           # Equivalente a set_xlim
                    self.pf_axes[n].setLabel('bottom', 'dB')                  # Equivalente a set_xlabel
                    self.pf_axes[n].showGrid(x=True, y=False)   
                    self.pf_axes[n].getAxis('left').setStyle(showValues=False)
          
                    self.pf_axes[n].setTitle(" ")

                if self.colorbar:
                    cmap = plt.get_cmap(self.colormap)
                    lut = (cmap(numpy.linspace(0, 1, 256))[:, :3] * 255).astype(numpy.ubyte)

                    gradient = (numpy.linspace(self.zmin,self.zmax , 256)[::-1]).reshape(-1, 1)
                    gradient = numpy.flipud(gradient)

                    colorbar_img = pg.ImageItem(gradient.T)
                    colorbar_img.setLookupTable(lut)
                    transform = QtGui.QTransform()
                    # transform.scale(1, 0.7)
                    # colorbar_img.setTransform(transform)
                    colorbar_img.setLevels([self.zmin, self.zmax])

                    self.cb_axes[n].colorbar = colorbar_img
                    self.cb_axes[n].addItem(self.cb_axes[n].colorbar)

                    self.cb_axes[n].setXRange(0,3.5)
                    self.cb_axes[n].setYRange(0,256)

                    #Creamos ticks 

                    tick_values = [self.zmin,int((self.zmin+self.zmax)*0.5),self.zmax]

                    for value in tick_values:
                        
                        value = self.__todecimate(value)
                        y_pos = 256 * (value - self.zmin) / (self.zmax - self.zmin)
                        
                        
                        if y_pos<0:
                            y_pos=0
                       
                        # Crear texto (anchor=(0, 0.5) lo alinea centrado verticalmente)
                        text = pg.TextItem(text=f"{value:.0f}", color="k", anchor=(0, 0.3))
                        text.setPos(1.3, y_pos+6)  # X fuera de la barra, Y mapeado
                        self.cb_axes[n].addItem(text) 
                        tick_x0 = 1  # inicio del guion
                        tick_x1 = 1.3  # final del guion (más corto que antes)

                        tick = pg.PlotDataItem(
                            [tick_x0, tick_x1],
                            [y_pos, y_pos],
                            pen=pg.mkPen('k', width=1)
                        )
                        self.cb_axes[n].addItem(tick)
                                                                    
              
                else:
                    ax.cbar = None 
                
                ax.setXRange(xmin, xmax)
                ax.setYRange(ymin, ymax)
           

                ax.firsttime = False    

                if self.grid:
                    ax.showGrid(x=True, y=True, alpha=0.3)

            if not self.polar:
                title_text = '{} {} {}'.format(
                    self.titles[n],
                    self.getDateTime(self.data.max_time).strftime('%Y-%m-%d %H:%M:%S'),
                    self.time_label)

                ax.setTitle(title_text, size='8pt',color='k')             
            else:
                ax.setTitle('{}'.format(self.titles[n]),size='8pt',color='k')
        
                ax.setYRange(-90, 90)
                ax.setXRange(-90,90)

                #Dibujamos circulos concentricos 

                for r in numpy.arange(0,90,20):
                    circle = QtWidgets.QGraphicsEllipseItem(-r, -r, r * 2, r * 2)

                    circle.setPen(pg.mkPen(0.2))
                    ax.addItem(circle)

                    label = pg.TextItem(text=str(int(r)),anchor=(0.5,0.5))
                    x,y = r*numpy.cos(numpy.pi/4),r*numpy.sin(numpy.pi/4)
                    label.setPos(x,y)
                    ax.addItem(label)

        if self.firsttime:
            pass
            # print("No implementado el subplot Adjust.")
    
    def clear_figures(self):
        
        for ax in self.axes + self.pf_axes + self.cb_axes:
                try:
                    ax.setTitle("")  # borra el título
                    ax.setLabel('left', "")  # borra etiqueta eje Y
                    ax.setLabel('bottom', "")  # borra etiqueta eje X
                    ax.enableAutoRange()
                    ax.firsttime = True
                except:
                    pass
            # if hasattr(ax, 'cbar') and ax.cbar:
            #     ax.cbar.remove()
    
    def save_figure(self):
        #Save only one fig.

        if (self.data.max_time - self.save_time) <= self.save_period:
            return
        self.save_time = self.data.max_time

        if self.throttle == 0:
            figname = os.path.join(
                self.save,
                self.save_code,
                '{}_{}.png'.format(                
                    self.save_code,
                    self.getDateTime(self.data.max_time).strftime(
                        '%Y%m%d_%H%M%S'
                        ),
                    )
                )
            log.log('Saving figure: {}'.format(figname), self.name)
            if not os.path.isdir(os.path.dirname(figname)):
                os.makedirs(os.path.dirname(figname))
            screenshot = self.window.grab()
            screenshot.save(figname)
        figname = os.path.join(
            self.save,
            '{}_{}.png'.format(
                self.save_code,
                self.getDateTime(self.data.min_time).strftime(
                    '%Y%m%d'
                    ),
                )
            )
        log.log('Saving figure: {}'.format(figname), self.name)
        if not os.path.isdir(os.path.dirname(figname)):
            os.makedirs(os.path.dirname(figname))

        screenshot = self.window.grab()
        screenshot.save(figname)
        
    def __plot(self):
        
        '''
        Main function to plot, format and save figures
        #Only a one fig
        '''

        self.plot()
        self.format()       

        if self.nrows ==0 or self.nplots == 0:
            log.warning('No data', self.name)
            self.window.setWindowTitle(
                'No data'
            )
        
        self.window.setWindowTitle(
            '{} - {}'.format(self.title, self.getDateTime(self.data.max_time).strftime('%Y/%m/%d'))
        )

        if self.show:

            self.window.show()
            pgpause(0.1)


        if self.save:
            self.save_figure()

        if self.server:
            self.send_to_server()
    def send_to_server(self):
        '''
        '''
 

        if self.exp_code == None:
            log.warning('Missing `exp_code` skipping sending to server...')
        
        last_time = self.data.max_time
        interval = last_time - self.sender_time
        if interval < self.sender_period:
            return

        self.sender_time = last_time
        
        attrs = ['titles', 'zmin', 'zmax', 'tag', 'ymin', 'ymax']
        for attr in attrs:
            value = getattr(self, attr)
            if value:
                if isinstance(value, (numpy.float32, numpy.float64)):
                    value = round(float(value), 2)
                self.data.meta[attr] = value
        if self.colormap == 'jet':
            self.data.meta['colormap'] = 'Jet'
        elif 'RdBu' in self.colormap:
            self.data.meta['colormap'] = 'RdBu'
        else:
            self.data.meta['colormap'] = 'Viridis'
        self.data.meta['interval'] = int(interval)

        self.sender_queue.append(last_time)
        
        while True:
            try:
                tm = self.sender_queue.popleft()
            except IndexError:
                break
            msg = self.data.jsonify(tm, self.save_code, self.plot_type)
            self.socket.send_string(msg)
            socks = dict(self.poll.poll(2000))
            if socks.get(self.socket) == zmq.POLLIN:
                reply = self.socket.recv_string()
                if reply == 'ok':
                    log.log("Response from server ok", self.name)
                    time.sleep(0.1)
                    continue
                else:
                    log.warning(
                        "Malformed reply from server: {}".format(reply), self.name)
            else:
                log.warning(
                    "No response from server, retrying...", self.name)
            self.sender_queue.appendleft(tm)
            self.socket.setsockopt(zmq.LINGER, 0)
            self.socket.close()
            self.poll.unregister(self.socket)
            self.socket = self.context.socket(zmq.REQ)
            self.socket.connect(self.server)
            self.poll.register(self.socket, zmq.POLLIN)
            break
    
    def __update(self, dataOut, timestamp):
        '''
        '''

        metadata = {
            'yrange': dataOut.heightList,
            'interval': dataOut.timeInterval,
            'channels': dataOut.channelList
        }
        
        data, meta = self.update(dataOut)
        metadata.update(meta)
        self.data.update(data, timestamp, metadata)

    def setup(self):
        '''
        This method should be implemented in the child class, the following
        attributes should be set:

        self.nrows: number of rows
        self.ncols: number of cols
        self.nplots: number of plots (channels or pairs)
        self.ylabel: label for Y axes
        self.titles: list of axes title 

        '''
        raise NotImplementedError

    def plot(self):
        '''
        Must be defined in the child class, the actual plotting method
        '''
        raise NotImplementedError

    def update(self, dataOut):
        '''
        Must be defined in the child class, update self.data with new data
        '''
        
        data = {
            self.CODE: getattr(dataOut, 'data_{}'.format(self.CODE))
        }
        meta = {}

        return data, meta
    
    def run(self, dataOut, **kwargs):
        '''
        Main plotting routine
        '''

        if self.isConfig is False:
            self.__setup(**kwargs)

            if self.localtime:
                self.getDateTime = datetime.datetime.fromtimestamp
            else:
                self.getDateTime = datetime.datetime.utcfromtimestamp

            self.data.setup()
            self.isConfig = True
            if self.server:
                self.context = zmq.Context()
                self.socket = self.context.socket(zmq.REQ)
                self.socket.connect(self.server)
                self.poll = zmq.Poller()
                self.poll.register(self.socket, zmq.POLLIN)

        tm = getattr(dataOut, self.attr_time)
        
        if self.data and 'time' in self.xaxis and (tm - self.tmin) >= self.xrange*60*60:
            print("Borrando datos")
            self.save_time = tm
            self.__plot()
            self.tmin += self.xrange*60*60
            self.data.setup()
            # self.clear_figures()

        self.__update(dataOut, tm)

        if self.isPlotConfig is False:
            self.__setup_plot()
            self.isPlotConfig = True
            if self.xaxis == 'time':
                dt = self.getDateTime(tm)
                if self.xmin is None:
                    self.tmin = tm
                    self.xmin = dt.hour    
                minutes = (self.xmin-int(self.xmin)) * 60
                seconds = (minutes - int(minutes)) * 60
                self.tmin = (dt.replace(hour=int(self.xmin), minute=int(minutes), second=int(seconds)) -
                        datetime.datetime(1970, 1, 1)).total_seconds()
                if self.localtime:
                    self.tmin += time.timezone

                if self.xmin is not None and self.xmax is not None:
                    self.xrange = self.xmax - self.xmin

        if self.throttle == 0:
            self.__plot()
        else:
            self.__throttle_plot(self.__plot)#, coerce=coerce)

    def close(self):

        if self.data and not self.data.flagNoData:
            self.save_time = 0
            self.__plot()
        if self.data and not self.data.flagNoData and self.pause:
            pgpause(10)