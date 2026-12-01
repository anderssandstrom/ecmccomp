#==============================================================================
# validateGeneric.cmd
#-d /**
#-d   \brief Common script for validation
#-d   \author Anders Sandström
#-d   \file

epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${CH_ID=1}>=1 and ${CH_ID=1}<=${SLAVE_CHANNELS=0} and floor(${CH_ID=1})=${CH_ID=1}","#-","")
${DIE=}ecmcExit("Error: CH_ID must be an integer within the slave channel range")
epicsEnvUnset(DIE)
