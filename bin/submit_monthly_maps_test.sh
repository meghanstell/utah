#!/bin/bash
#PBS -N UtMM
#PBS -A P48500028
#PBS -l select=1:ncpus=2:mem=20GB
#PBS -l walltime=24:00:00
#PBS -q casper
##PBS -J 0-5
#PBS -j oe
#PBS -o /glade/derecho/scratch/meghan/Utah/qsub/logs
#PBS -m abe
#PBS -M meghan@ucar.edu
##PBS -l place=scatter

#------------------------------------------------------------------------------------------------------------
# Set TMPDIR
#------------------------------------------------------------------------------------------------------------
 
 export TMPDIR="/glade/derecho/scratch/meghan/tmp"
 mkdir -p ${TMPDIR}

 export QSUB_STASH="/glade/derecho/scratch/meghan/Utah/qsub/logs"
 mkdir -p ${QSUB_STASH}

export WORKDIR="/glade/derecho/scratch/meghan/Utah/utah"

#-----------------------------
# modules
 module load ncl
 module load nco
#-----------------------------
cd ${WORKDIR}
. /glade/work/meghan/miniforge3/etc/profile.d/mamba.sh
. /glade/work/meghan/miniforge3/etc/profile.d/conda.sh
mamba activate dorn

#------------------------------------------------------------------------------------------------------------
# set run, year, and month
#------------------------------------------------------------------------------------------------------------
# months=("11" "12" "01" "02" "03" "04")
# month=${months[$PBS_ARRAY_INDEX]}

#------------------------------------------------------------------------------------------------------------
# Main
#------------------------------------------------------------------------------------------------------------

# COLUMNS=200 /glade/work/meghan/miniforge3/envs/dorn/bin/python -u bin/create_maps_surf.py --sv-file /glade/campaign/ral/hap/meghan/Utah/data/CONUS404/cat_surf/SV_${month}.nc cool --all
COLUMNS=200 /glade/work/meghan/miniforge3/envs/dorn/bin/python -u  bin/create_maps_surf.py \
    --sv-file /glade/campaign/ral/hap/meghan/Utah/data/CONUS404/cat_surf/monthly/SV_2000_03.nc \
    --dom-file data/domain/wrfconstants_usgs404_utah.nc \
    --shp-file data/shapefiles/RozaBasin.shp  \
    cool --all
#----------------------------------------------------------------------------------
# qsub ./bin/submit_monthly_maps.sh
#----------------------------------------------------------------------------------
