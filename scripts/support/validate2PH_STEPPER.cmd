#==============================================================================
# validate2PH_STEPPER.cmd
#-d /**
#-d   \brief Script for validation of 2PH STEPPER
#-d   \author Anders Sandström
#-d   \file

epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"'2PH_STEPPER' in '${SLAVE_TYPE=}'","#-","")
${DIE=}ecmcExit("Error: Component and slave do not match")

#- Keep the motor rating. For a named motor, default to the lower rating.
#- The generic motor uses -1 and requires an explicit run current.
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${DRV_I_MAX_MA=0}>0 and (${MOT_I_MAX_MA=-1}= -1 or ${MOT_I_MAX_MA=-1}>0)","#-","")
${DIE=}ecmcExit("Error: Invalid stepper motor or drive current rating")
ecmcEpicsEnvSetCalcTernary(STEPPER_RUN_DEFAULT,"${MOT_I_MAX_MA=-1}>${DRV_I_MAX_MA}",${DRV_I_MAX_MA},${MOT_I_MAX_MA=-1})
epicsEnvSet(I_MAX_MA_VALID,"${I_MAX_MA=${STEPPER_RUN_DEFAULT}}")
epicsEnvUnset(STEPPER_RUN_DEFAULT)
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${I_MAX_MA_VALID=0}>=1 and floor(${I_MAX_MA_VALID=0})=${I_MAX_MA_VALID=0}","#-","")
${DIE=}ecmcExit("Error: I_MAX_MA run current must be a positive integer in mA")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${I_MAX_MA_VALID}<=${DRV_I_MAX_MA}","#-","")
${DIE=}ecmcExit("Error: I_MAX_MA run current exceeds the drive limit")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${MOT_I_MAX_MA=-1}= -1 or ${I_MAX_MA_VALID}<=${MOT_I_MAX_MA=-1}","#-","")
${DIE=}ecmcExit("Error: I_MAX_MA run current exceeds the motor rating")

epicsEnvSet(I_STDBY_MA_VALID,"${I_STDBY_MA=${MOT_I_STDBY_MA=-1}}")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${I_STDBY_MA_VALID=-1}>=0 and floor(${I_STDBY_MA_VALID=-1})=${I_STDBY_MA_VALID=-1}","#-","")
${DIE=}ecmcExit("Error: I_STDBY_MA standby current must be a non-negative integer in mA")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${I_STDBY_MA_VALID}<=${I_MAX_MA_VALID}","#-","")
${DIE=}ecmcExit("Error: I_STDBY_MA standby current exceeds run current")

ecmcEpicsEnvSetCalc(I_MAX_MA_VALID,"${I_MAX_MA_VALID}","%d")
ecmcEpicsEnvSetCalc(I_STDBY_MA_VALID,"${I_STDBY_MA_VALID}","%d")

epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${MOT_U_MAX_MV=0}>0 and ${DRV_U_MAX_MV=0}>0","#-","")
${DIE=}ecmcExit("Error: Missing or invalid motor or drive voltage rating")
ecmcEpicsEnvSetCalcTernary(STEPPER_VOLTAGE_DEFAULT,"${MOT_U_MAX_MV}>${DRV_U_MAX_MV}",${DRV_U_MAX_MV},${MOT_U_MAX_MV})
epicsEnvSet(U_NOM_MV_VALID,"${U_NOM_MV=${STEPPER_VOLTAGE_DEFAULT}}")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${U_NOM_MV_VALID=0}>0 and ${U_NOM_MV_VALID}<=${STEPPER_VOLTAGE_DEFAULT}","#-","")
${DIE=}ecmcExit("Error: U_NOM_MV must be positive and within the motor and drive ratings")
epicsEnvUnset(STEPPER_VOLTAGE_DEFAULT)
epicsEnvUnset(DIE)
