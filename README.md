# Utah



```
Cut Conus 404 data to (-115.0,-108.5,36.0,43.0) domain
Once that is cut I'll look at the NC files to see what additional variables we need for cloud maps (QCLOUD for sure)
```

-----------



## Utah

### Domain Bounds

| Lo Lat | Hi Lat | Lo Lon | Hi Lon |
| ------ | ------ | ------ | ------ |
| 36.0   | 43.0   | -115.0 | -108.5 |




|  Frame   |   Lower-Left   |   Upper-Right  |
| -------- | -------------- | -------------- |
| Lon, Lat | ( -115, 36.0)  | (-108.5, 43.0) |
| ii , jj  | (  250, 400 )  | ( 500  , 675 ) |


Make Sub Domain Map - Bear River Basin
region=[-113.0,-109.0, 40.0, 43.5],

Wind Rose Sites
SiteALat = 41.3
SiteALon = -111.75
fig.plot(x=SiteALon, y=SiteALat, style="c0.3c", color="red", pen="black",label='SiteA')

SiteBLat = 40.5
SiteBLon = -111.75
fig.plot(x=SiteBLon, y=SiteBLat, style="c0.3c", color="blue", pen="black",label='SiteB')

SiteCLat = 40.8
SiteCLon = -109.4
fig.plot(x=SiteCLon, y=SiteCLat, style="c0.3c", color="green", pen="black",label='SiteC')


Add Basins
HUC 4-1601
HUC 4 1602
HUC 4 1404
HUC 4 1406

https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Hydrography/NHD/HU8/Shape/ 
https://www.arcgis.com/apps/mapviewer/index.html?url=https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer&source=sd

Data Storage:
glade/campaign/ral/hap/meghan/Utah

```
ilonLL=250
ilonUR=500
ilonUR_stag=501

jlatLL=400
jlatUR=675
jlatUR_stag=676
```


```mermaid
---
title: Order of Execution
---
flowchart TD
	recut[Recut CONUS to desired domain]
	svc[Create Seed Variable Files]
	mmask[Create Site Masks]
	amask[Apply Masks to Seed Variables]
	wrose[Create Wind Roses]
	mmaps[Create Monthly Maps]
	smaps[Create Season Maps]
	recut --> svc
	mmask --> amask
	svc --> amask
	amask --> wrose
	svc --> mmaps
	svc --> smaps
```


```mermaid
---
title: Order of Execution
---
flowchart TD
	subgraph rc["Recut CONUS"]
        %% a("submit_recut_conus.sh") -- "for year in `seq 1979 2022`; do qsub -v YEAR=${year} ./bin/submit_recut_conus.sh ; done" --> b{{"make_3d_analysis_files_utah.sh"}}
        rca("submit_recut_conus.sh") --> rcb{{"make_3d_analysis_files_utah.sh"}}
    end
    subgraph cd["Create Domain Terrain Map"]
        cda("utah_domain.ipynb")
    end
	subgraph csv["Create Seed Variable Files"]
        %% a("submit_sv_calcs.sh") -- "for year in `seq 1979 2022`; do qsub -v YEAR=${year} ./bin/submit_sv_calcs.sh ; done" --> b{{"run_sv_calcs.sh.sh"}}
        csva("submit_sv_calcs.sh") --> csvb{{"run_sv_calcs.sh.sh"}}
    end
	subgraph csm["Create Site Masks"]
        %% a("submit_make_mask.sh") -- "qsub ./bin/submit_make_mask.sh" --> b{{"make_mask.py"}}
        csma("submit_make_mask.sh") --> csmb{{"make_mask.py"}}
    end
	subgraph asm["Apply Masks to Seed Variables"]
        %% a("submit_mask_site.sh") -- "for year in `seq 1979 2022`; do qsub -v YEAR=${year},REGION=SiteA ./bin/submit_mask_site.sh ; done" --> b{{"make_site.sh"}}
        asma("submit_mask_site.sh") --> asmb{{"make_site.sh"}}
    end
	subgraph cwr["Create Wind Roses"]
        cwra("Windroses.ipynb")
    end
	subgraph cmm["Create Monthly Maps"]
        %% a("submit_monthly_maps.sh") -- "qsub ./bin/submit_monthly_maps.sh" --> b{{"create_maps.py"}}
        cmma("submit_monthly_maps.sh") --> cmmb{{"create_maps.py"}}
    end
	subgraph csmap["Create Season Maps"]
        %% a("submit_season_maps.sh") -- "qsub ./bin/submit_season_maps.sh" --> b{{"create_maps.py"}}
        csmapa("submit_season_maps.sh") --> csmapb{{"create_maps.py"}}
    end
    subgraph cmw["Create Monthly Winds"]
        %% a("submit_monthly_wind.sh") -- "qsub ./bin/submit_monthly_wind.sh" --> b{{"create_maps.py"}}
        cmwa("submit_monthly_wind.sh") --> cmwb{{"create_maps.py"}}
    end
	subgraph csw["Create Season Winds"]
        %% a("submit_season_wind.sh") -- "qsub ./bin/submit_season_wind.sh" --> b{{"create_maps.py"}}
        cswa("submit_season_wind.sh") --> cswb{{"create_maps.py"}}
    end

	rc --> csv
    rc --> cd
	csm --> asm
	csv --> asm
	asm --> cwr
	csv --> cmw
    csv --> cmm
	csv --> csmap
    csv --> cmw
	csv --> csw

```



```mermaid
journey
    title Domain Project
    section Aggregate the Data
      Recut CONUS404 WRF Data: 1: qsub, bash
      Calculate Seeding Criteria: 3: qsub, bash
      Concatenate Seeding Criteria: 2: qsub, bash
      Create Site Masks: 5: qsub, python
      Apply Site Masks: 3: qsub, bash
    section Plotting
      Create Monthly Maps: 3: qsub, python
      Create Monthly Winds: 3: qsub, python
      Create Season Maps: 1: qsub, python
      Create Season Winds: 1: qsub, python

```


## Cut CONUS WRF Output to Resized Domain


```bash
for year in `seq 1979 2022`; do
    qsub -v YEAR=${year} ./bin/submit_recut_conus.sh
done
```



## Calculate Seeding Criteria Files from Resized WRF Output Files


```bash
for year in `seq 1979 2022`; do 
    qsub -v YEAR=${year} ./bin/submit_sv_calcs.sh
done
```


## Concatenate Seeding Criteria Files

```bash
# Use QSUB to concatenate Seeding_criteria_*.nc 
# into aggregate SV*.nc files for Seeding Criteria Analysis
#
# data_root=/glade/derecho/scratch/meghan/Roza/data/CONUS404

## Concatenate all 
##      ${data_dir}/SeedingVariables/Seeding_criteria_${year}-${month}*.nc
##            
## into ${data_dir}/cat/monthly/SV_${year}_${month}.nc files
##
## Input : ${data_dir}/SeedingVariables
## Output: ${data_dir}/cat/monthly/SV_${year}_${month}.nc
for year in `seq 1979 2022`; do 
    qsub -v YEAR=${year} ./bin/submit_cat_sc_year_month.sh
done


# Wait for all the submitted jobs above to complete before proceeding

## Cat all ${data_dir}/cat/monthly/SV_${year}_${month}.nc
##    into ${data_dir}/cat/SV_${month}.nc files
##
## Input : ${data_dir}/cat/monthly/SV_${year}_${month}.nc
## Output: ${data_dir}/cat/SV_${month}.nc
for month in "11" "12" "01" "02" "03" "04"; do 
    qsub -v MONTH=${month} ./bin/submit_cat_sc_month.sh
done



# Wait for all the submitted jobs above to complete before proceeding

## Cat all ${data_dir}/cat/SV_${month}.nc
##    into ${data_dir}/cat/SV_Season.nc
##
## Input : ${data_dir}/cat/SV_${month}.nc
## Output: ${data_dir}/cat/SV_Season.nc
qsub ./bin/submit_cat_sc_season.sh

```

## Create Site Masks
```bash
qsub ./bin/submit_make_mask.sh
```

## Apply Site Masks to Seeding Criteria Variables

```bash
for year in `seq 1979 2022`; do 
    qsub -v YEAR=${year},REGION=SiteA ./bin/submit_mask_site.sh
    qsub -v YEAR=${year},REGION=SiteB ./bin/submit_mask_site.sh
    qsub -v YEAR=${year},REGION=SiteC ./bin/submit_mask_site.sh
done

for year in `seq 1979 2022`; do 
    qsub -v YEAR=${year},REGION=BearBasin ./bin/submit_mask_site.sh
    qsub -v YEAR=${year},REGION=FranklinBasin ./bin/submit_mask_site.sh
done
```

---------------------


## Create Maps

### Create Monthly Maps

Data is aggregated and plotted for the individual months of interest (November - April) over the entire dataset duration

- [x] As_LWC (mean)
- [x] Gs_LWC (mean)
- [x] As_Tc (mean)
- [x] Gs_TC (mean)
- [x] Ground Frequency of Seedable Conditions
    - Where ( -18 < Gs_TC < -6 ) && ( Gs_LWC > 0.01 )
- [x] Air Frequency of Seedable Conditions
    - Where ( -18 < As_TC < -6 ) && ( As_LWC > 0.01 )

All of the above maps are created by running:
```bash
qsub ./bin/submit_monthly_maps.sh
```

- [x] Wind Contour Animation (Monthly)
    - [x] 700mb Wind Contour Animation (Monthly)
    - [x] 850mb Wind Contour Animation (Monthly)

The monthly-scoped Wind Contour Animations are created buy running:
```bash
qsub ./bin/submit_monthly_wind.sh
```


### Create Season Maps

Data is aggregated and plotted for all combined months of interest (November - April) for all years in the dataset (e.g., water years 1980-2022)

- [x] As_LWC (mean)
- [x] Gs_LWC (mean)
- [x] As_Tc (mean)
- [x] Gs_TC (mean)
- [x] Ground Frequency of Seedable Conditions
    - Where ( -18 < Gs_TC < -6 ) && ( Gs_LWC > 0.01 )
- [x] Air Frequency of Seedable Conditions
    - Where ( -18 < As_TC < -6 ) && ( As_LWC > 0.01 )

All of the above maps are created by running:
```bash
qsub ./bin/submit_season_maps.sh
```

- [x] Wind Contour Animations (Season)
    - [x] 700mb Wind Contour Animation (Season)
    - [x] 850mb Wind Contour Animation (Season)

The monthly-scoped Wind Contour Animations are created buy running:
```bash
qsub ./bin/submit_season_wind.sh
```





----------

## 20250512


```
Remake seeding variable files with the bottom two levels of the CONUS404 model
Make precip files (the Qrain etc, everything all of it)

J = 0 bottom row (0m)
J = 1 second row (50m)
File from 0m-500 in 100 increments 


"PREC_ACC_NC", \
"LWC_SURF", "Tc_SURF",  "CLOUD_SURF", "U_SURF", "V_SURF", "Z_SURF", \
"LWC_050M", "Tc_050M",  "CLOUD_050M", "U_050M", "V_050M", "Z_050M", \

Maps:
    No air and ground - Surface and 50m labels
    SLW Frequency Map at Surface and at 50m
    Temperature map at surface and 50m 
    Frequency of SLW with precip (SLW >= 0.01 g/kg, and precip >=0.001mm), Frequency of SLW without precip 

    Map of average cloud depth during SLW events (up to 500m) SLW >= 0.01 is present 
    Map of Cloud depth in 10m increments (Which areas are fog 0m) (Qcloud)
    Frequency of cloud depth when SLW is present  (QCloud up to 500m, QCloud Threshold 0.01 g/kg, SLW threshold >=0.01 g/kg)

Plots:
    Histogram frequencies of temperatures 0m and 50m: 0 to -1degreesC = Melt Risk, (-1 to -6 degrees C)= Ideal, (-6 to -8) degrees C  = AgI Overlap

Domain Map:
    Add HUC 4 watershedsWatersheds /glade/u/home/cweeks/IDWR/watersheds
    Add highways
    Add windrose locations
    Bear Basin: 
        40.720783°N, -111.2010173°W
    Franklin Basin: 
        41.9498° N and 111.5814° W

Windroses: 
    Surface, 10m, 50m winds,  (different color bar without white)
    6 sets: 
        Winds at surface, 10m and 50m 
        SLW colder than 0 degrees
        Precip greater than 0.001 mm
        Add two windrose locations
        Bear Basin
        Franklin Basin

year=2022
for ff in `find . -iname "Seeding_criteria_${year}*nc"`; do ncks -h -O -4 -L 5  ${ff} ${ff} ; done
```


```
python bin/create_maps_surf.py \
    --sv-file data/svfiles/SV_1979_11.nc \
    --dom-file data/domain/wrfconstants_usgs404_utah.nc \
    --shp-file data/shapefiles/RozaBasin.shp  \
    cool --all
```


## 20250623

frequency:
 - frequency LWC with precip present >0.001mm and 
 - frequency of LWC without precip

 - Frequency temperature plots of -6 and colder vs 
 - frequency of temperature from 0 to -6

Difference plots:
 - frequency temperature of -6 and colder vs 
 - frequency of temperature from 0 to -6

cross sections:
 - Transect 1: (-112.35,41.95 to -110.8,41.95)
 - Transect 2: (-112.35,41.80 to -110.6,41.80)

 ncap2 -s "XLONG_new[\$Time,\$south_north,\$west_east]=XLONG" wrfconstants_usgs404_utah_p.nc wrfconstants_usgs404_utah_p2.nc
 ncap2 -s "P=PH" wrfconstants_usgs404_utah_p3.nc wrfconstants_usgs404_utah_p3.nc

ncks -C -x -vXLAT,XLONG wrfconstants_usgs404_utah_p2.nc wrfconstants_usgs404_utah_p3.nc

 
 ;XLONG_new[Time,south_north,west_east]=XLONG;PB_new[Time,south_north,west_east]=PB' wrfconstants_usgs404_utah_p.nc wrfconstants_usgs404_utah_p2.nc



 ## 20250716
  - Frequency of Seedable Conditions Map for Liquid Propane (-6 < T < -1 && LWC >= 0.01 g/kg)
  - Cross-Section
  - Skew-T for each SNOTEL
  - QICE/QSNOW/QRAIN/QGRAUP Histogram per SNOTEL
  - Frequency Bar Chart of LWC with/without Precip