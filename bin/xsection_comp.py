# Note: Original x-sec code for cloud properties by Sisi Chen May 2024.
# Note: Heavily modified by Michelle Harrold for vertical velocity and compositing.

from netCDF4 import Dataset
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from matplotlib.colors import BoundaryNorm
from datetime import datetime
import pandas as pd
import logging
import re
import platform
import numpy as np
import glob
import os
import xarray as xr
np.float_ = np.float64
import xwrf
import wrf
from wrf import (getvar, to_np, latlon_coords, vertcross,
                 interpline, CoordPair)

import matplotlib
import pandas as pd
from rich.logging import RichHandler
from rich.traceback import install
from rich.console import Console
from rich.syntax import Syntax
from rich.table import (Column, Table)

matplotlib.rcParams['mathtext.fontset'] = 'stix'
matplotlib.rcParams['font.family'] = 'STIXGeneral'

install(show_locals=True, suppress=['click', 'rich',  'rich_click'])

logging.basicConfig(
    level=os.environ.get('DORN_LOGLEVEL', 'INFO'), 
    format=" [%(name)s] :: %(message)s", 
    datefmt="[%X] ", 
    handlers=[
        RichHandler(
            console=Console(width=200, force_terminal=True),
            locals_max_length=None, 
            locals_max_string=None)])
logger=logging.getLogger(__name__)
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
data_dir = os.path.join(root_dir, 'data')
# Reference file. This is used to get terrain info. 
# You could also just use the terrain info from the nth file used in the compositing.
# wrf_file = '/glade/campaign/univ/wyom0146/harrold/2020010206/wrfprd.1km_era5_mynn_ctrl_thin/wrfout_d01_2020-01-02_18:00:00_thin'
# wrf_file='/glade/derecho/scratch/meghan/Utah/data/CONUS404/wrfconstants_usgs404_utah_p3.nc'
# wrf_file='/glade/derecho/scratch/meghan/Utah/data/CONUS404/wrfconstants_usgs404_utah.nc'
# wrf_file='/glade/campaign/collections/rda/data/d559000/INVARIANT/wrfconstants_usgs404.nc'
# wrf_file='/glade/derecho/scratch/meghan/Utah/data/CONUS404/cut/1979/12/2d/wrf2d_d01_1979-12-01_00:00:00.nc'
# wrf_file='/glade/campaign/collections/rda/data/d559000/INVARIANT/USGS404_geo_em_d01.nc'
wrf_file='/glade/derecho/scratch/meghan/Utah/data/CONUS404/cut/1979/12/wrf3d_d01_1979-12-01_00:00:00.nc'

# original_var=ref_file.variables['XLAT']
# new_var = ref_file.createVariable('XLAT_T', original_var.dtype, ('Time',) + original_var.dimensions)
# new_var[:] = original_var[:][np.newaxis, ...] 
# # del ref_file.variables['XLAT']
# # ref_file.renameVariable('XLAT_T', 'XLAT')

# original_var=ref_file.variables['XLONG']
# new_var = ref_file.createVariable('XLONG_T', original_var.dtype, ('Time',) + original_var.dimensions)
# new_var[:] = original_var[:][np.newaxis, ...] 
# del ref_file.variables['XLONG']
# ref_file.renameVariable('XLONG_T', 'XLONG')


# Glob files you want in the composite
# glob_files = glob.glob('/glade/derecho/scratch/harrold/wwdc/paper/ns/*/wrfprd.1km_era5_mynn_ctrl_thin')

# '/glade/derecho/scratch/meghan/Utah/data/CONUS404/cut/${YEAR}/${MONTH}'
# glob_files = glob.glob('/glade/campaign/ral/hap/meghan/Utah/data/CONUS404/cat_wrf/monthly/*.nc')

def read_netcdfs(files, dim, transform_func=None):
    def process_one_path(path):
        logger.info(f'Loading "{path}"')
        # use a context manager, to ensure the file gets closed after use
        with xr.open_dataset(path) as ds:
            # transform_func should do some sort of selection or
            # aggregation
            if transform_func is not None:
                ds = transform_func(ds)
            # load all data from the transformed dataset, to ensure we can
            # use it after closing each original file
            ds.load()
            return ds

    paths = sorted(glob.glob(files))
    datasets = [process_one_path(p) for p in paths]
    _combined = xr.concat(datasets, dim)
    return _combined

# here we suppose we only care about the combined mean of each file;
# you might also use indexing operations like .sel to subset datasets
# combined = read_netcdfs(
#     '/glade/campaign/ral/hap/meghan/Utah/data/CONUS404/cat_wrf/monthly_avg/*.nc', 
#     dim='Time',
#     # transform_func=lambda ds: ds.squeeze()
#     )

# combined = combined.mean('Time')
# combined = combined.squeeze()
data_file='/glade/campaign/ral/hap/meghan/Utah/data/CONUS404/cat_wrf/wrf3d_Season_avg.nc'
if re.match(r'^(MT|galactica).*$', platform.node()):
    wrf_file=os.path.join(data_dir, 'domain', 'wrfconstants_usgs404_utah.nc')
    data_file=os.path.join(data_dir, 'svfiles', 'wrf3d_Season_avg.nc')

ref_file = Dataset(wrf_file)#, 'r+')
_ref_file =Dataset(
    'temp', 
    mode="w", 
    clobber=True, 
    diskless=True, 
    persist=False, 
    keepweakref=False, 
    memory=None, 
    encoding=None, 
    parallel=False, 
    comm=None, 
    info=None, 
    format='NETCDF4')

_ref_file.setncatts(ref_file.__dict__)
_ref_file.setncatts(dict(
    MAP_PROJ=1,
    STAND_LON = -97.9,
    POLE_LAT=90.0,
    POLE_LON=0.0,
    TRUELAT1=30.0,
    TRUELAT2=50.0,
    DX=4000.0,
    DY=4000.0
    ))
# copy dimensions
for name, dimension in ref_file.dimensions.items():
    _ref_file.createDimension(
        name, (len(dimension) if not dimension.isunlimited() else None))
    
# copy all file data except for the excluded
for name, variable in ref_file.variables.items():
    # if name not in toexclude:
    if name in ['XLAT', 'XLONG']:
        x = _ref_file.createVariable(name, variable.datatype, ('Time',) + variable.dimensions)
        _ref_file[name][:] = ref_file[name][:]
        logging.getLogger().info(f'{x.shape=}')
    else:
        x = _ref_file.createVariable(name, variable.datatype, variable.dimensions)
        _ref_file[name][:] = ref_file[name][:]
    # copy variable attributes all at once via dictionary
    _ref_file[name].setncatts(ref_file[name].__dict__)

# _ref_file.variables['XLAT'] = ref_file.variables[np.newaxis, :]


combined = xr.open_dataset(data_file)
combined = combined.squeeze()
# Open the individual wrfouts and concat them
# ds_per_comp = []
# for m in glob_files:
#   ds_per_file = [xr.open_mfdataset([wrf_file]) for wrf_file in glob.glob(os.path.join(m,'wrfout_*00:00_thin'))]
#   ds_per_comp = xr.concat(ds_per_file,'Time')

# print(ds_per_comp)
logger.info(f'{combined=}')

# Take the mean/composite across all times
# qcloud = ds_per_comp['QCLOUD'].mean(dim='Time')
# qrain = ds_per_comp['QRAIN'].mean(dim='Time')
# qice = ds_per_comp['QICE'].mean(dim='Time')
# qsnow = ds_per_comp['QSNOW'].mean(dim='Time')
# qgraup = ds_per_comp['QGRAUP'].mean(dim='Time')

qcloud = combined['QCLOUD']
qrain = combined['QRAIN']
qice = combined['QICE']
qsnow = combined['QSNOW']
qgraup = combined['QGRAUP']

w_comp_mean_all = combined['W']
# Destagger w to unstaggered grid
w_comp_mean_all_destag = w_comp_mean_all.xwrf.destagger()

# For this plot, combine cloud+rain for liquid and ice+snow+graupel for ice
lwc = qcloud + qrain
iwc = qice + qsnow + qgraup

def handle_transect(lats_para_xsec, lons_para_xsec, name):
    logger.info(f'Handle Transect: {lats_para_xsec=}, {lons_para_xsec=}, {name=}')
    # Lat / lon start / end pairs to take the cross-section
    # NS
    # Transect 1: (-112.35,41.95 to -110.8,41.95)
    # Transect 2: (-112.35,41.8 to -110.6,41.8)
    # lats_para_xsec = [  41.95,   41.95]
    # lons_para_xsec = [-112.35, -110.80]

    # MB
    #lats_para_xsec = [41.32, 41.46]
    #lons_para_xsec = [-106.65, -106.0]

    cross_start = CoordPair(lat=lats_para_xsec[0], lon=lons_para_xsec[0] )
    cross_end = CoordPair(lat=lats_para_xsec[1], lon=lons_para_xsec[1])

    def w_xsection():
        logger.info(f'w_xsection: {lats_para_xsec=}, {lons_para_xsec=}, {name=}')
        # Set up colormap
        # wa var
        cmap_wa = plt.cm.seismic
        # levels_wa = MaxNLocator(nbins=60).tick_values(-6.5, 6.5)
        levels_wa = MaxNLocator(nbins=100).tick_values(-1, 1)
        norm_wa = BoundaryNorm(levels_wa, ncolors=cmap_wa.N, clip=False)

        ####### Start to plot x-sec for each wrfout file
        plt.rc('font', size=20)

        # Get the trrain and height from ref file
        # ter = getvar(ref_file, "ter", timeidx=None, meta=False, squeeze=False)
        # ht = getvar(ref_file, "z", timeidx=None, meta=False, squeeze=False)
        # hgt=ref_file['HGT']
        ter= ref_file['HGT']
        ht = combined['Z'].xwrf.destagger()

        # Get the lat/lon points
        # lats, lons = latlon_coords(ter)
        # lats, lons = latlon_coords(hgt)
        
        wa = w_comp_mean_all_destag
        #print(wa)

        wa_cross = vertcross(wa, ht, 
                            wrfin=_ref_file,
                            start_point=cross_start,
                            end_point=cross_end,
                            latlon=True, meta=True)
    
        # wa_cross = vertcross(wa, hgt, wrfin=ref_file,
        #                     start_point=cross_start,
        #                     end_point=cross_end,
        #                     latlon=True, meta=True)

        # To remove the slight gap between the contours and terrain due to the
        # contouring of gridded data, a new vertical grid spacing, and model grid
        # staggering, fill in the lower grid cells with the first non-missing value
        # for each column.

        #Make a copy of the z cross data. Let's use regular numpy arrays for this.
        wa_cross_filled = np.ma.copy(to_np(wa_cross))

        # For each cross section column, find the first index with non-missing
        # values and copy these to the missing elements below.
        for i in range(wa_cross_filled.shape[-1]):
            column_vals = wa_cross_filled[:,i]
            first_idx = int(np.transpose((column_vals > -10).nonzero())[0])
            wa_cross_filled[0:first_idx, i] = 0

        # Get the terrain heights along the cross section line
        ter_line = interpline(ter[0], wrfin=_ref_file, start_point=cross_start,
                            end_point=cross_end)
        # ter_line = interpline(hgt, wrfin=ref_file, start_point=cross_start,
        #                     end_point=cross_end)
                
        # Create the figure
        fig = plt.figure(figsize=(14,8))
        ax_cross = plt.axes()
        xs = np.arange(0, wa_cross.shape[-1], 1)
        ys = to_np(wa_cross.coords["vertical"])

        distance = []
        dx=_ref_file.getncattr('DX')/1000
        x = 0
        coord_pairs = to_np(wa_cross.coords["xy_loc"])
        for i in np.arange(coord_pairs.shape[0]):
            distance.append(np.round(x,1))
            # x += 1 # dx of model in km -- THIS IS IMPORTANT TO CHECK/SET
            x += dx
                    
        xs = distance
        # Set colorbar location
        cb_wa = fig.add_axes([0.93,0.2,.02,.6])
            
        if wa_cross_filled.max() >= levels_wa[0]:
            wa_contours = ax_cross.contourf(xs,
                                ys,
                                wa_cross_filled,
                                levels=levels_wa,
                                cmap=cmap_wa,
                                norm=norm_wa,
                                zorder=0, 
                                antialiased = True, 
                                extend="both")
                                # norm=norm_wa,zorder=0, alpha = 0.6, antialiased = True, extend="both")
            # Show colobar
            cbar = fig.colorbar(wa_contours,orientation='vertical', label='Vertical Velocity (m/s)',cax=cb_wa)
                
        # Set the x-ticks to use latitude and longitude labels.
        coord_pairs = to_np(wa_cross.coords["xy_loc"])
        x_ticks = np.arange(coord_pairs.shape[0])
        x_labels = [pair.latlon_str(fmt="{:.2f}, {:.2f}")
                    for pair in to_np(coord_pairs)]

        # Fill in the mountain area
        ht_fill = ax_cross.fill_between(xs, 0, to_np(ter_line),
                                    facecolor="grey",edgecolor='black',zorder=10)
        ax_cross.set_ylim(1000,6000)
        # Set the x-axis and  y-axis labels
        ax_cross.set_yticks(np.arange(1000,6000,1000))
        ax_cross.set_yticklabels(np.arange(1,6,1))
        ax_cross.set_xlabel("Distance (km)")
        ax_cross.set_ylabel("Height (km)")
        ax_cross.tick_params(axis='both')
            
        ax_cross.set_title(f'Cross-section of Vertical Velocity: Utah {name}\n({cross_start.lon}, {cross_start.lat}) -- ({cross_end.lon}, {cross_end.lat})', fontsize=20)
        fig.savefig(f"UT_xsec_composite_wa_{name}.png", bbox_inches = "tight")
        logger.info(f'w_xsection: {lats_para_xsec=}, {lons_para_xsec=}, {name=} saved to "UT_xsec_composite_wa_{name}.png"')

    def water_xsection():
        logger.info(f'water_xsection: {lats_para_xsec=}, {lons_para_xsec=}, {name=}')
        # Set up colormap
        # Water
        cmap_liquid = plt.cm.Blues
        # levels_liquid = MaxNLocator(nbins=40).tick_values(0.0, .5)
        levels_liquid = MaxNLocator(nbins=40).tick_values(0.0, 0.05)
        norm_liquid = BoundaryNorm(levels_liquid, ncolors=cmap_liquid.N, clip=False)

        # Ice
        cmap_ice=plt.cm.RdPu
        # levels_ice = MaxNLocator(nbins=20).tick_values(0.0, 1.0)
        levels_ice = MaxNLocator(nbins=20).tick_values(0.0, 0.05)
        norm_ice = BoundaryNorm(levels_ice, ncolors=cmap_ice.N, clip=False)

        ####### Start to plot x-sec for each wrfout file
        plt.rc('font', size=20)

        # Get the trrain and height from ref file
        # ter = getvar(ref_file, "ter")
        # ht = getvar(ref_file, "z")
        if False:
            _ht = ref_file['HGT'][:]
            ht = np.broadcast_to(_ht, (50,_ht.shape[1],_ht.shape[2])).copy()
            ht[1:50]=0

        ter= ref_file['HGT']
        ht = combined['Z'].xwrf.destagger()

        # Get the lat/lon points
        # lats, lons = latlon_coords(ter)
        # lats, lons = latlon_coords(ht)
        
        # liquid_cross = vertcross(lwc, ht, wrfin=ref_file,
        #                 start_point=cross_start,
        #                 end_point=cross_end,
        #                 latlon=True, meta=True)
        liquid_cross = vertcross(lwc, ht, wrfin=_ref_file,
                        start_point=cross_start,
                        end_point=cross_end,
                        latlon=True, meta=True, projection=wrf.WrfProj(MAP_PROJ=1))

        # ice_cross   = vertcross(iwc, ht, wrfin=ref_file,
        #                 start_point=cross_start,
        #                 end_point=cross_end,
        #                 latlon=True, meta=True)
        ice_cross   = vertcross(iwc, ht, wrfin=_ref_file,
                        start_point=cross_start,
                        end_point=cross_end,
                        latlon=True, meta=True, projection=wrf.WrfProj(MAP_PROJ=1))

        # To remove the slight gap between the contours and terrain due to the
        # contouring of gridded data, a new vertical grid spacing, and model grid
        # staggering, fill in the lower grid cells with the first non-missing value
        # for each column.

        #Make a copy of the z cross data. Let's use regular numpy arrays for this.
        liquid_cross_filled = np.ma.copy(to_np(liquid_cross)*1e3)
        ice_cross_filled =  np.ma.copy(to_np(ice_cross)*1e3)

        # For each cross section column, find the first index with non-missing
        # values and copy these to the missing elements below.
        for i in range(liquid_cross_filled.shape[-1]):
            column_vals = liquid_cross_filled[:,i]
            # Let's find the lowest index that isn't filled. The nonzero function
            # finds all unmasked values greater than 0.
            first_idx = int(np.transpose((column_vals > -10).nonzero())[0])
            liquid_cross_filled[0:first_idx, i] = liquid_cross_filled[first_idx, i]

        for i in range(ice_cross_filled.shape[-1]):
            column_vals = ice_cross_filled[:,i]
            first_idx = int(np.transpose((column_vals > -10).nonzero())[0])
            ice_cross_filled[0:first_idx, i] = ice_cross_filled[first_idx, i]

        # Get the terrain heights along the cross section line
        ter_line = interpline(ter[0], wrfin=_ref_file, start_point=cross_start,
                            end_point=cross_end)
        # ter_line = interpline(ht, wrfin=_ref_file, start_point=cross_start,
        #                     end_point=cross_end)
                
        # Create the figure
        fig = plt.figure(figsize=(14,8))
        ax_cross = plt.axes()
        xs = np.arange(0, liquid_cross.shape[-1], 1)
        ys = to_np(liquid_cross.coords["vertical"])

        dx=_ref_file.getncattr('DX')/1000
        distance = []
        x = 0
        coord_pairs = to_np(liquid_cross.coords["xy_loc"])
        for i in np.arange(coord_pairs.shape[0]):
            distance.append(np.round(x,1))
            # x += 1 # dx of model in km -- THIS IS IMPORTANT TO CHECK/SET
            x += dx
            
                    
        xs = distance
        #### Set colorbar location
        cb_liquid = fig.add_axes([0.93,0.2,.02,.6])
        cb_ice = fig.add_axes([1.06,0.2,.02,.6])

        if liquid_cross_filled.max() >= levels_liquid[0]:
            liquid_contours = ax_cross.contourf(xs,
                                ys,
                                to_np(liquid_cross_filled),
                                levels=levels_liquid,
                                cmap=cmap_liquid,
                                norm=norm_liquid,
                                extend="max")
            # Show colobar
            cbar = fig.colorbar(liquid_contours,orientation='vertical', label='Liquid water',cax=cb_liquid)

        if ice_cross_filled.max() >= levels_ice[0]:
            ice_contours = ax_cross.contour(xs,
                                ys,
                                to_np(ice_cross_filled),
                                # linewidths=0.3,
                                levels=levels_ice,
                                cmap=cmap_ice,
                                norm = norm_ice,
                                extend="max")
            cbar = fig.colorbar(ice_contours,orientation='vertical', label='Ice water',cax=cb_ice,alpha=0.4)

        # Set the x-ticks to use latitude and longitude labels.
        coord_pairs = to_np(liquid_cross.coords["xy_loc"])
        x_ticks = np.arange(coord_pairs.shape[0])
        x_labels = [pair.latlon_str(fmt="{:.2f}, {:.2f}")
                    for pair in to_np(coord_pairs)]

        # Fill in the mountain area
        ht_fill = ax_cross.fill_between(xs, 0, to_np(ter_line),
                                    facecolor="grey",edgecolor='black',zorder=10)
        ax_cross.set_ylim(1000,6000)
        # Set the x-axis and  y-axis labels
        ax_cross.set_yticks(np.arange(1000,6000,1000))
        ax_cross.set_yticklabels(np.arange(1,6,1))
        ax_cross.set_xlabel("Distance (km)")
        ax_cross.set_ylabel("Height (km)")
        ax_cross.tick_params(axis='both')
            
        ax_cross.set_title(f'Cross-section of Microphysical Fields: Utah {name}\n({cross_start.lon}, {cross_start.lat}) -- ({cross_end.lon}, {cross_end.lat})', fontsize=20)
        fig.savefig(f"UT_xsec_composite_water_{name}.png", bbox_inches = "tight")
        logger.info(f'water_xsection: {lats_para_xsec=}, {lons_para_xsec=}, {name=} saved to "UT_xsec_composite_water_{name}.png"')

    w_xsection()
    water_xsection()


# Lat / lon start / end pairs to take the cross-section
    # NS
    # Transect 1: (-112.35,41.95 to -110.8,41.95)
    # Transect 2: (-112.35,41.8 to -110.6,41.8)
    # lats_para_xsec = [  41.95,   41.95]
    # lons_para_xsec = [-112.35, -110.80]

# Transect 1: (-112.35,41.95 to -110.8,41.95)
# Transect 2: (-112.35,41.8 to -110.6,41.8)
lats_para_xsec = [  41.95,   41.95]
lons_para_xsec = [-112.35, -110.80]
name='Transect1'
handle_transect(lats_para_xsec, lons_para_xsec, name)

lats_para_xsec = [   41.8,   41.80]
lons_para_xsec = [-112.35, -110.60]
name='Transect2'
handle_transect(lats_para_xsec, lons_para_xsec, name)