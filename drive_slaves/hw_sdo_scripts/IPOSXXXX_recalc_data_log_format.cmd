#- Recalc technosoft data format
#- MACROS:
#-   IN_VAL: data for value to convert
#-   OUT_FORMAT : Output format (default %04x)
#-  The result will be stored in (please cleanup after use)
#-    IPOS_OUT_VAL
#-    IPOS_OUT_EXP
#- Example Kp:
#-  Kp=KPI/32767*2^SFTKPI
#- How many divisions with 2 is needed to get below 1
#- x=log(ECMC_KPI_TEMP)/log(2)

epicsEnvUnset(DIE)
ecmcEpicsEnvSetCalcTernary(DIE,"${IN_VAL=-1}>=0 and ${IN_VAL=-1}<=16384","#-","")
${DIE=}ecmcExit("Error: IPOS gain conversion requires IN_VAL in the range 0 to 16384")
epicsEnvUnset(DIE)

#- Values from 0 through 1 use exponent zero. Keep the logarithm defined at zero.
ecmcEpicsEnvSetCalc(IPOS_OUT_EXP,"ceil(log(max(1,${IN_VAL}))/log(2))","%d")
ecmcEpicsEnvSetCalc(IPOS_OUT_VAL,"${IN_VAL}*32767/pow(2,${IPOS_OUT_EXP})","${OUT_FORMAT=%04x}")
ecmcEpicsEnvSetCalc(IPOS_OUT_EXP,"${IPOS_OUT_EXP}","${OUT_FORMAT=%04x}")
