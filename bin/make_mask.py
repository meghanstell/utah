
import numpy as np
import os
import xarray as xr
from rich.logging import RichHandler
from rich.traceback import install
from rich.console import Console
from rich.syntax import Syntax
from rich.table import (Column, Table)
import rich_click as click
from collections import namedtuple
import logging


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

outpath = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'masks'))

LonLat = namedtuple('LatLon', ['x','y'])

generators={
    "SiteA": LonLat(y=41.3,x=-111.75),
    "SiteB": LonLat(y=40.5,x=-111.75),
    "SiteC": LonLat(y=40.8,x=-109.4),
    "BearBasin": LonLat(y=40.720783,x=-111.2010173),
    "FranklinBasin": LonLat(y=41.9498,x=-111.5814),
}

_logger = logging.getLogger(os.path.splitext(os.path.basename(__file__))[0])

_domain_file='/glade/derecho/scratch/meghan/Utah/utah/data/domain/wrfconstants_usgs404_utah.nc'
_logger.info(f'Loading {_domain_file}')
domain_data=xr.open_dataset(_domain_file)
domain_data=domain_data.squeeze()
_logger.info('Done.')

for gen_name, llo in generators.items():
    outfile = os.path.join(outpath, "{}.nc".format(gen_name))
    alat=llo.y
    alon=llo.x
    _logger.info(f'{alat=}, {alon=}, {outfile=}')

    abslat  = np.abs(domain_data.XLAT-alat)
    abslon  = np.abs(domain_data.XLONG-alon)
    c       = np.maximum(abslon,abslat)
    ([xloc],[yloc]) = np.where(c == np.min(c))
    _logger.info(f'{[xloc]=},{[yloc]=}')

    maskzero = np.zeros((domain_data.sizes['south_north'],domain_data.sizes['west_east']))
    maskzero[xloc,yloc] = 1

    _logger.info('Building Dataset')
    mask = xr.Dataset(data_vars = dict(
            mask=(["south_north","west_east"],maskzero),
        ),
        coords = dict(
            XLONG = (["south_north","west_east"],domain_data.XLONG.values),
            XLAT  = (["south_north","west_east"],domain_data.XLAT.values),
        ),
    )
    _logger.info(f'{outfile=}')
    mask.to_netcdf(outfile)
