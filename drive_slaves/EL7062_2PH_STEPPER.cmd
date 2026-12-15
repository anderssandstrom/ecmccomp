#==============================================================================
# EL7062_2PH_STEPPER.cmd
#-d /**
#-d   \brief SDOS for EL7062 drive
#-d   \details Parametrization of EL7062
#-d   \author Anders Sandström
#-d   \file
#-d   \note Max current= 3 A
#-d   \note Max voltage= 48 V
#-d   \param MACROS         (optional) Special macros, depending on component/slave type:
#-d          2PH_STEPPER    (general 2PH stepper cfgs):
#-d              I_MAX_MA     : Run current [mA] (Used to reduce max torque)
#-d              I_STDBY_MA   : Standby current [mA]
#-d              U_NOM_MV     : Supply voltage [mV]
#-d              INV_DIR      : Invert motor direction (0 = not invert (default), 1 = invert dir)
#-d              R_COIL_MOHM  : Coil resistance in mOhm
#-d              L_COIL_UH    : Coil inductance in uH
#-d */

#- Drive type
epicsEnvSet(SLAVE_TYPE,"2PH_STEPPER")

#- Supported macros
epicsEnvSet(SUPP_MACROS,"I_MAX_MA,I_STDBY_MA,U_NOM_MV,R_COIL_MOHM,L_COIL_UH,STEPS,INV_DIR")

#- Currents
#- Only the selected slave's ECMCCFG setting can enable the higher limit.
#- Older ECMCCFG versions leave the per-slave setting undefined.
epicsEnvUnset(DRV_I_MAX_MA)
ecmcEpicsEnvSetCalcTernary(DRV_I_MAX_MA,"'${ECMC_S${COMP_S_ID}_EL7062_FAN=0}'=='1'",6000,5000)

#- Voltage
epicsEnvSet(DRV_U_MAX_MV,48000)

#- SDOS script
epicsEnvSet(SLAVE_SCRIPT,"EL7062_SDOS")

#- Channel count
epicsEnvSet(SLAVE_CHANNELS,"2")
