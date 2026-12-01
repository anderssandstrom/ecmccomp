#==============================================================================
# validateEL72XX_XXX_SERVO.cmd
#-d /**
#-d   \brief Common script for validation of EL72XX_OCT_SERVO and EL72XX_RES_SERVO
#-d   \author Anders Sandström
#-d   \file

#- Preserve the motor ratings. I_MAX_MA sets the drive's maximum current,
#- while the rated-current object is the reference for torque scaling.
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${MOT_I_MAX_MA=0}>0 and ${MOT_I_NOM_MA=0}>0 and ${MOT_I_NOM_MA=0}<=${MOT_I_MAX_MA=0}","#-","")
${DIE=}ecmcExit("Error: Motor requires positive MOT_I_NOM_MA and MOT_I_MAX_MA with nominal at or below maximum")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${DRV_I_NOM_MA=0}>0 and ${DRV_I_MAX_MA=0}>=${DRV_I_NOM_MA=0}","#-","")
${DIE=}ecmcExit("Error: Missing or invalid drive nominal or maximum current rating")
ecmcEpicsEnvSetCalcTernary(SERVO_CURRENT_DEFAULT,"${MOT_I_MAX_MA}>${DRV_I_MAX_MA}",${DRV_I_MAX_MA},${MOT_I_MAX_MA})
epicsEnvSet(I_MAX_MA_VALID,"${I_MAX_MA=${SERVO_CURRENT_DEFAULT}}")
epicsEnvUnset(SERVO_CURRENT_DEFAULT)
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${I_MAX_MA_VALID=0}>=1 and floor(${I_MAX_MA_VALID=0})=${I_MAX_MA_VALID=0}","#-","")
${DIE=}ecmcExit("Error: I_MAX_MA must be a positive integer in mA")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${I_MAX_MA_VALID}<=${DRV_I_MAX_MA}","#-","")
${DIE=}ecmcExit("Error: I_MAX_MA exceeds the drive maximum current")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${I_MAX_MA_VALID}<=${MOT_I_MAX_MA}","#-","")
${DIE=}ecmcExit("Error: I_MAX_MA exceeds the motor maximum current")

#- Keep the legacy explicit I_NOM_MA override used by EL72XX/MO7221.
epicsEnvSet(I_NOM_MA_VALID,"${I_NOM_MA=${MOT_I_NOM_MA}}")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${I_NOM_MA_VALID=0}>=1 and floor(${I_NOM_MA_VALID=0})=${I_NOM_MA_VALID=0} and ${I_NOM_MA_VALID=0}<=${MOT_I_NOM_MA}","#-","")
${DIE=}ecmcExit("Error: I_NOM_MA must be a positive integer at or below the motor nominal current")
#- A lower configured maximum can derate a motor without changing its nameplate.
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${I_NOM_MA_VALID}<=${DRV_I_NOM_MA} or ${I_MAX_MA_VALID}<=${DRV_I_NOM_MA}","#-","")
${DIE=}ecmcExit("Error: Motor nominal current exceeds the drive continuous rating, set I_MAX_MA at or below that rating")

ecmcEpicsEnvSetCalc(I_MAX_MA_VALID,"${I_MAX_MA_VALID}","%d")
ecmcEpicsEnvSetCalc(I_NOM_MA_VALID,"${I_NOM_MA_VALID}","%d")

epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${MOT_U_MAX_MV=0}>0 and ${DRV_U_MAX_MV=0}>0","#-","")
${DIE=}ecmcExit("Error: Missing or invalid motor or drive voltage rating")
ecmcEpicsEnvSetCalcTernary(SERVO_VOLTAGE_DEFAULT,"${MOT_U_MAX_MV}>${DRV_U_MAX_MV}",${DRV_U_MAX_MV},${MOT_U_MAX_MV})
epicsEnvSet(U_NOM_MV_VALID,"${U_NOM_MV=${SERVO_VOLTAGE_DEFAULT}}")
epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${U_NOM_MV_VALID=0}>0 and ${U_NOM_MV_VALID}<=${SERVO_VOLTAGE_DEFAULT}","#-","")
${DIE=}ecmcExit("Error: U_NOM_MV must be positive and within the motor and drive ratings")
epicsEnvUnset(SERVO_VOLTAGE_DEFAULT)
epicsEnvUnset(DIE)
