#==============================================================================
# validateBLDC.cmd
#-d /**
#-d   \brief Common script for validation of BLDC
#-d   \author Anders Sandström
#-d   \file

< ${ecmccomp_DIR}validateEL72XX_XXX_SERVO.cmd

#- MOT_L_COIL is in mH for BLDC. Accept the legacy alternative in uH.
epicsEnvSet(BLDC_INDUCTANCE_MH,"${MOT_L_COIL=${MOT_L_COIL_UH=-1000}/1000}")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"(${BLDC_INDUCTANCE_MH})>=0.2 and (${BLDC_INDUCTANCE_MH})<=655.35","#-","")
${DIE=}ecmcExit("Error: EL7411 requires winding inductance from 0.2 to 655.35 mH in MOT_L_COIL, or the equivalent in MOT_L_COIL_UH")
ecmcEpicsEnvSetCalc(BLDC_L_COIL_SDO,"(${BLDC_INDUCTANCE_MH})*100","%d")
epicsEnvUnset(BLDC_INDUCTANCE_MH)
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${MOT_R_COIL_MOHM=0}>0 and ${MOT_R_COIL_MOHM=0}<=2147483647","#-","")
${DIE=}ecmcExit("Error: EL7411 requires a positive MOT_R_COIL_MOHM (mOhm) within the SDO range")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${MOT_VELO_LIM=0}>0 and ${MOT_VELO_LIM=0}<=2147483647","#-","")
${DIE=}ecmcExit("Error: EL7411 requires a positive MOT_VELO_LIM (rpm) within the SDO range")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${MOT_THERM_CONST=0}>0 and ${MOT_THERM_CONST=0}<=65535","#-","")
${DIE=}ecmcExit("Error: EL7411 requires a positive MOT_THERM_CONST (0.1 s) within the SDO range")
epicsEnvUnset(DIE)
