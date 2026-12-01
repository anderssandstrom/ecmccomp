#==============================================================================
# MO7221_OCT_SDOS_EL72XX_OCT_SERVO.cmd
#-d /**
#-d   \brief Motor SDOs for the MO7221 OCT drive
#-d   \details Equivalent to the EL72XX OCT motor setup except that the
#-d            fixed-voltage MO7221 has no object 0x8010:19.
#-d   \author Anders Sandström
#-d   \file
#-d */

#- The MO7221-9016 supply is fixed at 24 V; consume the validated value without
#- attempting the EL72XX nominal-voltage write at 0x8010:19.
epicsEnvUnset(U_NOM_MV_VALID)

#- Motor max current
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8011,0x11,${I_MAX_MA_VALID},4)"
epicsEnvUnset(I_MAX_MA_VALID)

#- Motor rated current
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8011,0x12,${I_NOM_MA_VALID},4)"
epicsEnvUnset(MOT_I_NOM_MA)
epicsEnvUnset(I_NOM_MA)

#- Motor pole pairs
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8011,0x13,${MOT_POLE_PAIRS},1)"
epicsEnvUnset(MOT_POLE_PAIRS)

#- Torque constant
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8011,0x16,${MOT_TRQ_CONST_MNM_P_A},4)"
epicsEnvUnset(MOT_TRQ_CONST_MNM_P_A)

#- Winding inductance
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8011,0x19,${MOT_L_COIL},2)"
epicsEnvUnset(MOT_L_COIL)

#- Commutation offset
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8011,0x15,${MOT_COM_OFFSET_DEG},2)"
epicsEnvUnset(MOT_COM_OFFSET_DEG)

#- Motor thermal time constant [0.1 s]
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8011,0x2d,${MOT_THERM_CONST},2)"
epicsEnvUnset(MOT_THERM_CONST)

#- Motor speed limitation
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8011,0x1b,${MOT_VELO_LIM},4)"
epicsEnvUnset(MOT_VELO_LIM)

#- Current-loop proportional gain [0.1 V/A]
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8010,0x13,${CURR_KP=${MOT_CURR_KP}},2)"
epicsEnvUnset(MOT_CURR_KP)
epicsEnvUnset(CURR_KP)

#- Current-loop integral time
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8010,0x12,${CURR_TI=${MOT_CURR_TI}},2)"
epicsEnvUnset(MOT_CURR_TI)
epicsEnvUnset(CURR_TI)

#- Velocity-loop proportional gain
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8010,0x15,${VELO_KP=${MOT_VELO_KP}},4)"
epicsEnvUnset(MOT_VELO_KP)
epicsEnvUnset(VELO_KP)

#- Velocity-loop integral time
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8010,0x14,${VELO_TI=${MOT_VELO_TI}},4)"
epicsEnvUnset(MOT_VELO_TI)
epicsEnvUnset(VELO_TI)

#- Rotor moment of inertia
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8011,0x18,${MOT_ROT_INERTIA_GCM2},4)"
epicsEnvUnset(MOT_ROT_INERTIA_GCM2)

#- Brake application delay
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8012,0x12,${BRK_APP_DLY=${MOT_BRK_APP_DLY=0}},2)"
epicsEnvUnset(BRK_APP_DLY)
epicsEnvUnset(MOT_BRK_APP_DLY)

#- Brake release delay
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8012,0x11,${BRK_REL_DLY=${MOT_BRK_REL_DLY=0}},2)"
epicsEnvUnset(BRK_REL_DLY)
epicsEnvUnset(MOT_BRK_REL_DLY)

#- Invert motor polarity
ecmcConfigOrDie "Cfg.EcAddSdo(${COMP_S_ID},0x8010,0x65,${INV_DIR=0},1)"
epicsEnvUnset(INV_DIR)

#- Settings done
ecmcConfig "Cfg.EcSetSlaveSDOSettingsDone(${COMP_S_ID},${CH_ID=1},1)"
