;----------------------------------------------------------------------
; Output_seeding_criteria_CONUS_WYOCLIMO_AIR.ncl
;
;  Project : WYO precipitation and cloud seedibility study 
;
;  Purpose :
;            This is an NCL file for preparing 700 hPa level data from 
;            CONUS CTRL run.
;
;  Remarks : 1) Froude number computation is set up for each
;				range differently becaues of
;               range height and orientation.
;            2) U and V are rotated appropriately.
;            3) Instead of reading RAINNC + I_RAINNC and SNOWNC, this code
;               reads PREC_ACC_NC and SNOW_ACC_NC (hourly accumulation
;               as oppose to accumulation from model init)
;
; Usage    : ncl 'year =2000 month=01' output_seedingcriteria_IDWR.ncl
;
; Original Code from Lulin.  Modified by Kyoko Ikeda 6 December 2017
; Modified for IDWR by Courtney Weeks 6 October 2021
;            
;----------------------------------------------------------------------

load "$NCARG_ROOT/lib/ncarg/nclscripts/csm/gsn_code.ncl"
load "$NCARG_ROOT/lib/ncarg/nclscripts/csm/gsn_csm.ncl"
load "$NCARG_ROOT/lib/ncarg/nclscripts/csm/contributed.ncl"
load "$NCARG_ROOT/lib/ncarg/nclscripts/csm/shea_util.ncl"
load "$NCARG_ROOT/lib/ncarg/nclscripts/wrf/WRFUserARW.ncl"

begin
  ;*********************************************************;
  ;                    static variables                     ;
  ;*********************************************************;
  indir="/glade/derecho/scratch/meghan/Utah/data/CONUS404/cut/"
  outdir="/glade/campaign/ral/hap/meghan/Utah/data/CONUS404/SurfaceSeedingVariables/"
  month = sprinti("%0.2i",mm)

  delta_hg=50
  h_020m=20
  h_000m=0   ; 0-50m
  h_100m=100 ; 50-150m
  h_200m=200 ; 150-250m
  h_300m=300 ; 250-350m
  h_400m=400 ; 350-450m
  h_500m=500 ; 450-550m

  ;*********************************************************;
  ;                    Algorithm                            ;
  ;*********************************************************;

  f3d=systemfunc("/usr/bin/find " + indir + " -name 'wrf3d*_" + year + "-" + month + "*.nc'")

  nfile=dimsizes(f3d)-1
  do nf=0, nfile
    ; Open files for precipitation distraction
    af=f3d(nf)
    a = addfile(af,"r")
    bf = str_sub_str(af,"/wrf3d","/2d/wrf2d")
    b = addfile(bf,"r")
    Time = a->XTIME;
    time_vec := cd_calendar( Time(0) , 0)
    
    ; Start time loop to calcualte all MC and DC in each record over the entire domain
    time_stamp := sprinti("%0.4i", tointeger(time_vec(0,0))) + "-" + sprinti("%0.2i", tointeger(time_vec(0,1))) + "-" + sprinti("%0.2i", tointeger(time_vec(0,2))) + "_" + sprinti("%0.2i", tointeger(time_vec(0,3))) + "0000"
    print("Working on time: " + time_stamp )
    print( " wrf3d " + af )
    print( " ... processing " ) 
    print( " " ) 
    
    cf = outdir + "Seeding_criteria_"+ time_stamp +".nc"
    
    if (fileexists(cf)) then
      print("File exists. Next file ... ")
      continue
    end if

    ; mdims(0) = time, mdims(1) = z, mdims(2) = y, mdims(3) = x
    mdims = getfilevardimsizes(a,"QVAPOR") ; get some dimension sizes for the file
    prec_acc_nc=b->PREC_ACC_NC
    prec_acc_nc@_FillValue=-999.
    ter = a->Z(:,0,:,:)*1.
    index=ter
    index@_FillValue=-999.0

    ; Full level height in m
    hgt=1.*a->Z
    ; Half level height (mass center)
    height=(hgt(:,1:mdims(1),:,:)+hgt(:,0:mdims(1)-1,:,:))*0.5 ;wrf_user_getvar(a,"height",0)
    height_agl=height
    height_agl=0.

    ; Variable used for interpolation (both AMSL and AGL)
    do k=0,mdims(1)-1
      height_agl(:,k,:,:)=height(:,k,:,:)-ter
    end do

    index_010m=where(height.gt.h_000m .and. height.lt.h_020m,1.,-999.)
    index_010m@_FillValue=-999.
    index_100m=where(height.gt.h_100m-delta_hg .and. height.lt.h_100m+delta_hg,1.,-999.)
    index_100m@_FillValue=-999.
    index_200m=where(height.gt.h_200m-delta_hg .and. height.lt.h_200m+delta_hg,1.,-999.)
    index_200m@_FillValue=-999.
    index_300m=where(height.gt.h_300m-delta_hg .and. height.lt.h_300m+delta_hg,1.,-999.)
    index_300m@_FillValue=-999.
    index_400m=where(height.gt.h_400m-delta_hg .and. height.lt.h_400m+delta_hg,1.,-999.)
    index_400m@_FillValue=-999.
    index_500m=where(height.gt.h_500m-delta_hg .and. height.lt.h_500m+delta_hg,1.,-999.)
    index_500m@_FillValue=-999.

    ; CTT CBH CDP
    top_index= new((/mdims(0),mdims(1),mdims(2),mdims(3)/),float)
    top_index = top_index@_FillValue
    base_index = top_index

    CTT = new((/mdims(0),mdims(2),mdims(3)/),float)
    CTT = CTT@_FillValue
    CDP = CTT
    CBH = CTT

    ; Initialize the target mask
    index=1.

    ; Hydrometeors for MC
    tk=a->TK
    tc=tk-273.15
    z=a->Z(:,1:mdims(1),:,:)
    qcloud=a->QCLOUD

    tc_surf=tc(:,0,:,:)
    tc_surf@_FillValue=-999.
    tc_050m=tc(:,1,:,:)
    tc_050m@_FillValue=-999.
    tc_010m=dim_avg_n(tc*index_010m,1)
    tc_010m@_FillValue=-999.
    tc_100m=dim_avg_n(tc*index_100m,1)
    tc_100m@_FillValue=-999.
    tc_200m=dim_avg_n(tc*index_200m,1)
    tc_200m@_FillValue=-999.
    tc_300m=dim_avg_n(tc*index_300m,1)
    tc_300m@_FillValue=-999.
    tc_400m=dim_avg_n(tc*index_400m,1)
    tc_400m@_FillValue=-999.
    tc_500m=dim_avg_n(tc*index_500m,1)
    tc_500m@_FillValue=-999.

    z_surf=z(:,0,:,:)
    z_surf@_FillValue=-999.
    z_050m=z(:,1,:,:)
    z_050m@_FillValue=-999.
    z_010m=dim_avg_n(z*index_010m,1)
    z_010m@_FillValue=-999.
    z_100m=dim_avg_n(z*index_100m,1)
    z_100m@_FillValue=-999.
    z_200m=dim_avg_n(z*index_200m,1)
    z_200m@_FillValue=-999.
    z_300m=dim_avg_n(z*index_300m,1)
    z_300m@_FillValue=-999.
    z_400m=dim_avg_n(z*index_400m,1)
    z_400m@_FillValue=-999.
    z_500m=dim_avg_n(z*index_500m,1)
    z_500m@_FillValue=-999.

    cloud_surf=qcloud(:,0,:,:)
    cloud_surf@_FillValue=-999.
    cloud_050m=qcloud(:,1,:,:)
    cloud_050m@_FillValue=-999.
    cloud_010m=dim_avg_n(qcloud*index_010m,1)
    cloud_010m@_FillValue=-999.
    cloud_100m=dim_avg_n(qcloud*index_100m,1)
    cloud_100m@_FillValue=-999.
    cloud_200m=dim_avg_n(qcloud*index_200m,1)
    cloud_200m@_FillValue=-999.
    cloud_300m=dim_avg_n(qcloud*index_300m,1)
    cloud_300m@_FillValue=-999.
    cloud_400m=dim_avg_n(qcloud*index_400m,1)
    cloud_400m@_FillValue=-999.
    cloud_500m=dim_avg_n(qcloud*index_500m,1)
    cloud_500m@_FillValue=-999.

    lw=wrf_user_getvar(a,"QCLOUD",-1)+wrf_user_getvar(a,"QRAIN",-1)
    qt=lw+wrf_user_getvar(a,"QICE",-1)+wrf_user_getvar(a,"QSNOW",-1)+wrf_user_getvar(a,"QGRAUP",-1)

    _QCLOUD=wrf_user_getvar(a,"QCLOUD",-1)
    QCLOUD=dim_avg_n(_QCLOUD,1)
    _QRAIN=wrf_user_getvar(a,"QRAIN",-1)
    QRAIN=dim_avg_n(_QRAIN,1)
    _QICE=wrf_user_getvar(a,"QICE",-1)
    QICE=dim_avg_n(_QICE,1)
    _QSNOW=wrf_user_getvar(a,"QSNOW",-1)
    QSNOW=dim_avg_n(_QSNOW,1)
    _QGRAUP=wrf_user_getvar(a,"QGRAUP",-1)
    QGRAUP=dim_avg_n(_QGRAUP,1)

    index_qt=where(qt.ge. 1.e-6, 1., 0.)

    do xx = 0,mdims(3)-1
      do yy = 0,mdims(2)-1
        zz =0
        ;if there is cloud in this column
        temp = sum(index_qt(0,:,yy,xx))
        do while(temp .gt. 0.5)
          ;cloud base
          do while(index_qt(0,zz,yy,xx) .lt. 0.5 .and. zz .lt.mdims(1)-1)
              zz=zz+1
          end do

          if (zz .lt. 1) then
            base_index(0,zz,yy,xx)= 1.
          else
            base_index(0,zz-1,yy,xx) = 1.
          end if

          do while(index_qt(0,zz,yy,xx).gt.0.5 .and. zz.lt.mdims(1)-1)
            zz=zz+1
          end do

          top_index(0,zz-1,yy,xx) = 1.
          temp = 0.
        end do;temp
      end do ;;yy
    end do ;;xx

    CTT=dim_avg_n(tc*top_index,1)
    CBH=dim_avg_n(hgt(:,0:mdims(1)-1,:,:)*base_index,1)
    CDP=dim_avg_n(hgt(:,1:mdims(1),:,:)*top_index,1)-CBH
    CTT@_FillValue=-999.
    CBH@_FillValue=-999.
    CDP@_FillValue=-999.

    lwc_surf=lw(:,0,:,:)
    lwc_surf@_FillValue=-999.
    lwc_050m=lw(:,1,:,:)
    lwc_050m@_FillValue=-999.
    lwc_010m=dim_avg_n(index_010m*lw,1)*1000.
    lwc_100m=dim_avg_n(index_100m*lw,1)*1000.
    lwc_200m=dim_avg_n(index_200m*lw,1)*1000.
    lwc_300m=dim_avg_n(index_300m*lw,1)*1000.
    lwc_400m=dim_avg_n(index_400m*lw,1)*1000.
    lwc_500m=dim_avg_n(index_500m*lw,1)*1000.

    delete(tc)

    ; wind and instability
    uvmet=wrf_user_getvar(a,"uvmet",-1)
    ua=uvmet(0,:,:,:,:)
    va=uvmet(1,:,:,:,:)

    delete(uvmet)

    u_surf=ua(:,0,:,:)
    u_050m=ua(:,1,:,:)
    u_010m=dim_avg_n(ua*index_010m,1)
    u_100m=dim_avg_n(ua*index_100m,1)
    u_200m=dim_avg_n(ua*index_200m,1)
    u_300m=dim_avg_n(ua*index_300m,1)
    u_400m=dim_avg_n(ua*index_400m,1)
    u_500m=dim_avg_n(ua*index_500m,1)
    u_010m@_FillValue=-999.
    u_100m@_FillValue=-999.
    u_200m@_FillValue=-999.
    u_300m@_FillValue=-999.
    u_400m@_FillValue=-999.
    u_500m@_FillValue=-999.

    v_surf=va(:,0,:,:)
    v_050m=va(:,1,:,:)
    v_010m=dim_avg_n(va*index_010m,1)
    v_100m=dim_avg_n(va*index_100m,1)
    v_200m=dim_avg_n(va*index_200m,1)
    v_300m=dim_avg_n(va*index_300m,1)
    v_400m=dim_avg_n(va*index_400m,1)
    v_500m=dim_avg_n(va*index_500m,1)
    v_010m@_FillValue=-999.
    v_100m@_FillValue=-999.
    v_200m@_FillValue=-999.
    v_300m@_FillValue=-999.
    v_400m@_FillValue=-999.
    v_500m@_FillValue=-999.

    delete(ua)
    delete(va)
    delete(height)
    delete(height_agl)

    outcdf=addfile(cf, "c")

    setfileoption(outcdf, "Format","NetCDF4Classic")
    setfileoption(outcdf, "CompressionLevel", 5)
    setfileoption(outcdf,"DefineMode",True)
    
    dimNames = (/"Time", "south_north", "west_east"/)
    dimSizes = (/ 1 ,    276,  251 /)
    dimUnlim = (/ True , False, False/)

    filedimdef(outcdf, dimNames, dimSizes, dimUnlim)
    
    var_names = (/ "CBH",     "CDP",        "CTT",    "PREC_ACC_NC", \
      "QCLOUD",     "QRAIN",        "QICE",  "QSNOW", "QGRAUP", \
      "LWC_SURF", "Tc_SURF",  "CLOUD_SURF", "U_SURF", "V_SURF", "Z_SURF", \
      "LWC_050M", "Tc_050M",  "CLOUD_050M", "U_050M", "V_050M", "Z_050M", \
      "LWC_000M", "Tc_000M",  "CLOUD_000M", "U_000M", "V_000M", "Z_000M", \
      "LWC_100M", "Tc_100M",  "CLOUD_100M", "U_100M", "V_100M", "Z_100M", \
      "LWC_200M", "Tc_200M",  "CLOUD_200M", "U_200M", "V_200M", "Z_200M", \
      "LWC_300M", "Tc_300M",  "CLOUD_300M", "U_300M", "V_300M", "Z_300M", \
      "LWC_400M", "Tc_400M",  "CLOUD_400M", "U_400M", "V_400M", "Z_400M", \
      "LWC_500M", "Tc_500M",  "CLOUD_500M", "U_500M", "V_500M", "Z_500M"/)
    
    var_types = (/ "float",   "float",      "float",  "float", \
      "float",    "float",    "float",      "float",  "float", \
      "float",    "float",    "float",      "float",  "float",  "float", \
      "float",    "float",    "float",      "float",  "float",  "float", \
      "float",    "float",    "float",      "float",  "float",  "float", \
      "float",    "float",    "float",      "float",  "float",  "float", \
      "float",    "float",    "float",      "float",  "float",  "float", \
      "float",    "float",    "float",      "float",  "float",  "float", \
      "float",    "float",    "float",      "float",  "float",  "float", \
      "float",    "float",    "float",      "float",  "float",  "float"/)
    
    filevardef(outcdf, var_names, var_types, dimNames)
    
    outcdf->Time=Time
    ; CLOUD
    outcdf->CBH=(/CBH/)
    outcdf->CDP=(/CDP/)
    outcdf->CTT=(/CTT/)
    outcdf->PREC_ACC_NC=(/prec_acc_nc/)
    outcdf->QCLOUD=(/QCLOUD/)
    outcdf->QRAIN=(/QRAIN/)
    outcdf->QICE=(/QICE/)
    outcdf->QSNOW=(/QSNOW/)
    outcdf->QGRAUP=(/QGRAUP/)
    ; SURFACE -- tc, z, cloud, lwc, u, v
    outcdf->LWC_SURF=(/lwc_surf/)
    outcdf->Tc_SURF=(/tc_surf/)
    outcdf->CLOUD_SURF=(/cloud_surf/)
    outcdf->U_SURF=(/u_surf/)
    outcdf->V_SURF=(/v_surf/)
    outcdf->Z_SURF=(/z_surf/)
    ; 50m -- tc, z, cloud, lwc, u, v
    outcdf->LWC_050M=(/lwc_050m/)
    outcdf->Tc_050M=(/tc_050m/)
    outcdf->CLOUD_050M=(/cloud_050m/)
    outcdf->U_050M=(/u_050m/)
    outcdf->V_050M=(/v_050m/)
    outcdf->Z_050M=(/z_050m/)
    ; 010m [0-20m] -- tc, z, cloud, lwc, u, v
    outcdf->LWC_010M=(/lwc_010m/)
    outcdf->Tc_010M=(/tc_010m/)
    outcdf->CLOUD_010M=(/cloud_010m/)
    outcdf->U_010M=(/u_010m/)
    outcdf->V_010M=(/v_010m/)
    outcdf->Z_010M=(/z_010m/)
    ; 100m [50-150m] -- tc, z, cloud, lwc, u, v
    outcdf->LWC_100M=(/lwc_100m/)
    outcdf->Tc_100M=(/tc_100m/)
    outcdf->CLOUD_100M=(/cloud_100m/)
    outcdf->U_100M=(/u_100m/)
    outcdf->V_100M=(/v_100m/)
    outcdf->Z_100M=(/z_100m/)
    ; 200m [150-250m] -- tc, z, cloud, lwc, u, v
    outcdf->LWC_200M=(/lwc_200m/)
    outcdf->Tc_200M=(/tc_200m/)
    outcdf->CLOUD_200M=(/cloud_200m/)
    outcdf->U_200M=(/u_200m/)
    outcdf->V_200M=(/v_200m/)
    outcdf->Z_200M=(/z_200m/)
    ; 300m [150-250m] -- tc, z, cloud, lwc, u, v
    outcdf->LWC_300M=(/lwc_300m/)
    outcdf->Tc_300M=(/tc_300m/)
    outcdf->CLOUD_300M=(/cloud_300m/)
    outcdf->U_300M=(/u_300m/)
    outcdf->V_300M=(/v_300m/)
    outcdf->Z_300M=(/z_300m/)
    ; 400m [150-250m] -- tc, z, cloud, lwc, u, v
    outcdf->LWC_400M=(/lwc_400m/)
    outcdf->Tc_400M=(/tc_400m/)
    outcdf->CLOUD_400M=(/cloud_400m/)
    outcdf->U_400M=(/u_400m/)
    outcdf->V_400M=(/v_400m/)
    outcdf->Z_400M=(/z_400m/)
    ; 400m [150-250m] -- tc, z, cloud, lwc, u, v
    outcdf->LWC_500M=(/lwc_500m/)
    outcdf->Tc_500M=(/tc_500m/)
    outcdf->CLOUD_500M=(/cloud_500m/)
    outcdf->U_500M=(/u_500m/)
    outcdf->V_500M=(/v_500m/)
    outcdf->Z_500M=(/z_500m/)
  end do
end
