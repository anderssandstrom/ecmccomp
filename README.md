# ecmccomp: Components library for ecmc

[![Component regression tests](https://github.com/anderssandstrom/ecmccomp/actions/workflows/component-regression.yml/badge.svg?branch=master)](https://github.com/anderssandstrom/ecmccomp/actions/workflows/component-regression.yml)

This repo contains component configurations for ecmc. A component can be a motor, encoder or a special configuration.
Component configurations/parameters are stored in engineering units in files. Only one file per component is needed.

The applyComponent.cmd applies a component to an EtherCAT slave including:
* Validation that the slave supports the component. For instance a motor component can be applied to a drive-slave but not an encoder-slave.
* Validates that the custom macros are supported by the slave and component combination
* Applies the configuration (including conversion from engineering units to the units needed by the slave)

The same component configuration can therefore be used for different types of EtherCAT slaves.

## Examples

Some examples:
```
...
${SCRIPTEXEC} ${ecmccfg_DIR}addSlave.cmd,       "SLAVE_ID=14, HW_DESC=EL5042"
${SCRIPTEXEC} ${ecmccomp_DIR}applyComponent.cmd "COMP=Encoder-RLS-LA11-26bit-BISS-C, CH_ID=1"
${SCRIPTEXEC} ${ecmccomp_DIR}applyComponent.cmd "COMP=Encoder-RLS-LA11-26bit-BISS-C, CH_ID=2"
...
...
${SCRIPTEXEC} ${ecmccfg_DIR}addSlave.cmd,       "HW_DESC=EL7031"
${SCRIPTEXEC} ${ecmccomp_DIR}applyComponent.cmd "COMP=Motor-Generic-2Phase-Stepper,  MACROS='I_MAX_MA=1000, I_STDBY_MA=200, U_NOM_MV=24000, R_COIL_MOHM=1230,SPEED_RANGE=2'"
...
...
${SCRIPTEXEC} ${ecmccfg_DIR}addSlave.cmd,       "HW_DESC=EL7041-0052"
${SCRIPTEXEC} ${ecmccomp_DIR}applyComponent.cmd "COMP=Motor-Generic-2Phase-Stepper,  MACROS='I_MAX_MA=1500, I_STDBY_MA=1000, U_NOM_MV=48000, R_COIL_MOHM=1230'"
...
...
${SCRIPTEXEC} ${ecmccfg_DIR}addSlave.cmd,       "HW_DESC=EL7211-9014_ALL_INPUTS"
${SCRIPTEXEC} ${ecmccomp_DIR}applyComponent.cmd "COMP=Motor-Beckhoff-AM8111-XFX0,    MACROS='I_MAX_MA=1355'"
...
...
${SCRIPTEXEC} ${ecmccfg_DIR}addSlave.cmd,       "HW_DESC=EL9227-5500"
${SCRIPTEXEC} ${ecmccomp_DIR}applyComponent.cmd "COMP=Over-Curr-Prot, CH_ID=1,       MACROS='I_MAX_MA=4000'"
${SCRIPTEXEC} ${ecmccomp_DIR}applyComponent.cmd "COMP=Over-Curr-Prot, CH_ID=2,       MACROS='I_MAX_MA=2000'"
...
```

## Apply a component to a slave

The loader accepts the following arguments:

| Argument | Default | Description |
| --- | --- | --- |
| `COMP` | Required | Component name without the .cmd suffix |
| `COMP_S_ID` | Last slave added (`ECMC_EC_SLAVE_NUM`), otherwise 0 | Slave bus position |
| `EC_COMP_TYPE` | `ECMC_EC_COMP_TYPE`, falling back to `ECMC_EC_HWTYPE` | Slave component-support type |
| `CH_ID` | 1 | Channel on the slave |
| `MACROS` | Empty | Comma-separated component/slave-specific overrides |

Normally apply the component directly after adding the slave:

```iocsh
${SCRIPTEXEC} ${ecmccfg_DIR}addSlave.cmd "HW_DESC=EL7037"
${SCRIPTEXEC} ${ecmccomp_DIR}applyComponent.cmd "COMP=Motor-OrientalMotor-PK267JB-Parallel"
```

To configure a previously added slave, specify both its bus position and
component-support type. `HW_DESC` belongs to ecmccfg's `addSlave`, not
to `applyComponent`:

```iocsh
${SCRIPTEXEC} ${ecmccomp_DIR}applyComponent.cmd "COMP_S_ID=12,EC_COMP_TYPE=EL7037,COMP=Motor-OrientalMotor-PK267JB-Parallel,CH_ID=1,MACROS='I_MAX_MA=1000,I_STDBY_MA=100'"
```

## Component types

A component sets `COMP_TYPE`; the matching slave definition declares its
supported macros, channels and SDO script. Current types include:

| Group | Types |
| --- | --- |
| Motors/drives | `2PH_STEPPER`, `STEP_DIR`, `BLDC`, `EL72XX_OCT_SERVO`, `EL72XX_RES_SERVO`, `SMARACT_PIEZO` |
| Encoders | `INC_ENC`, `OPENLOOP_ENC`, `SSI_ENC`, `BISS_C_ENC` |
| Drive outputs | `POSITION_OUTPUT`, `PWM_OUTPUT` (currently N6) |
| Other | `CTRL_PARAMS`, `MULTI_AI`, `OVER_CURR_PROT`, `GENERIC` |

Examples and component declarations are in `motors/`, `encoders/`,
`drive_slaves/`, `misc/` and `ai/`. Slave-specific support is in the
corresponding `*_slaves/` directories.

## Slave configurations
Each type of ethercat slave has:
* A definition file defining what is supported. For instance, the EL7037 slave supports the component types "2PH_STEPPER" and "INC_ENC". Also, max current and voltage are listed here.
* A file containing conversions from the engineering unit parameter in the configuration file to actual values sent to hardware (SDOS)

## 2PH_STEPPER

The following variables needs to defined for a 2 phase stepper
Example:
```
#-d /**
#-d   \brief hardware script for Motor-OrientalMotor-PK267JB-Parallel
#-d   \details Parametrization of motor Oriental Motor PK267JB
#-d   \author Anders Sanddtröm
#-d   \file
#-d   \note Max current= 2 A
#-d   \note Max voltage= 48 V
#-d   \note Inductance per phase =3.54mH
#-d   \note Resistance = 2.4 Ohm
#-d */

#- Max Current [mA]
epicsEnvSet(MOT_I_MAX_MA,2000)

#- Nominal Current [mA]
epicsEnvSet(MOT_I_RUN_MA,${MOT_I_MAX_MA})

#- Standby Current [mA] (30% of max)
ecmcEpicsEnvSetCalc(MOT_I_STDBY_MA,"${MOT_I_RUN_MA}*0.3","%d")

#- Max Voltage [mV]
epicsEnvSet(MOT_U_MAX_MV,48000)

#- Motor Voltage at MOT_I_MAX_MA [mV]
epicsEnvSet(MOT_U_MV,4800)

#- Phase resistance [mOhm]
epicsEnvSet(MOT_R_COIL_MOHM,2400)

#- Phase inductance [uH]
epicsEnvSet(MOT_L_COIL_UH,4540)

#- Max Torque [Nmm]
epicsEnvSet(MOT_TRQ_MAX_NMM,1700)

#- Motor steps []
epicsEnvSet(MOT_STEPS,200)

#- Component TYPE []
epicsEnvSet(COMP_TYPE,2PH_STEPPER)

```
### BISS_C_ENC

See `encoders/Encoder-Generic-BISS-C.cmd` and `encoder_slaves/` for
component definitions and supported slave combinations.

## Slave types

## 2PH_STEPPER

```
#-d /**
#-d   \brief SDOS for EL7037 drive
#-d   \details Parametrization of EL7037
#-d   \author Anders Sanddtröm
#-d   \file
#-d   \note Max current= 1.5 A
#-d   \note Max voltage= 24 V
#-d */

#- Currents
epicsEnvSet(DRV_I_MAX_MA,1500)

#- Voltage
epicsEnvSet(DRV_U_MAX_MV,24000)

#- SDOS script
epicsEnvSet(SLAVE_SCRIPT,"EL70X7_SDOS")

#- Channel count
epicsEnvSet(SLAVE_CHANNELS,"1")

#- Drive type
epicsEnvSet(SLAVE_TYPE,2PH_STEPPER)
```




## Validation

When a component is applied to a slave a validation procedure is executed.

The following validations are made for all components:
* Check that the CH_ID is supported by the slave drive
* Check that the user macros are supported by the slave type

### Validation of 2PH_STEPPER components

`I_MAX_MA` is the run current in positive whole milliamps. For a named motor it
defaults to the lower of the motor and drive ratings. `I_STDBY_MA` defaults
to the motor's standby current and must be a whole number between zero and the run current.
Supply both values for the generic motor. Explicit current and voltage
settings outside the supported range stop component configuration before
the drive settings are applied.

On EL7062 and ED7062, set `FAN=1` when adding a slave with a fitted
fan. The component looks up that slave's fan setting via `COMP_S_ID`.
The limit is 6 A per channel with the fan and 5 A per channel when
`FAN=0` or when an older ECMCCFG omits the setting. ECMCCFG also checks
the combined current on versions with the terminal's startup sum check.

### Technosoft iPOS4808 current protection

The iPOS4808 configures the current-controller protection threshold
(`IMAXPROT`) to 150% of the validated run current, using 1638 counts/A:

```text
IMAXPROT = I_MAX_MA_VALID / 1000 * 1.5 * 1638
```

The validated current is already in mA, so division by 1000 converts it to A.
The separate run and standby current settings use 1638 counts/A without the
1.5 multiplier. The protection conversion correction does not change those
operating-current settings or `TIMAXPROT`.

### Validation of servo and BLDC components

`MOT_I_NOM_MA` is the motor's rated current and is used as the reference
for torque scaling. `I_MAX_MA` sets the configured maximum, which
defaults to the lower of the motor and drive maximum ratings. You can set
`I_MAX_MA` below the motor's nominal current to reduce the available torque.
The rated-current setting and torque scaling stay the same. EL72XX,
MO7221, and EL7411 use the motor component's rated current by default
and accept the same explicit `I_NOM_MA` environment override.

Current values must use the drive's current convention. EL7411 current
objects use peak mA. EL72XX variants can use RMS or peak mA depending on
the drive and firmware configuration. The component leaves that
interpretation as configured in the drive.

For EL7411 motors, specify `MOT_L_COIL` in mH or the legacy
`MOT_L_COIL_UH` in µH. The script converts it to the winding-inductance
object's 0.01 mH units.

## Nanotec N6 outputs

Use matching versions of ecmccfg and ecmccomp. ecmccfg provides PDO mappings,
records, panels and axis examples; ecmccomp provides startup SDO configuration.
Add the slave first, apply the motor component, then apply output components
before applying EtherCAT configuration.

- [Position-related output](docs/N6_position_output.md):
  `Drive-Generic-PositionOutput`, requires `RAW_POS=1` and `INV_DIR=0`.
  The documented direct position-output limit is 500 Hz.
- [Software PWM output](docs/N6_pwm_output.md):
  `Drive-Generic-PWMOutput`, 50–2000 Hz, 0–100% duty.

Both default to 5 V I/O and `ARM=0`. Outputs can coexist on different
physical outputs if shared electrical and position-unit settings are
compatible. Configure the motor before any output components; reapplying
the motor afterwards is rejected. These components do not save to flash.
Use ecmccfg's masked `PosOut01-Ena` through `PosOut03-Ena` PVs for arming.

Hardware options such as `RAW_POS`, `HOMING`, `CAPTURE` and `ANALOG_IN`
belong in addSlave's `OPT`, not component `MACROS`. See
ecmccfg's `examples/PSI/lab_setup/N6/` for configurations.

## Extending and installing components

The generic loader is `scripts/applyComponent.cmd`. It combines a component
file with `<EC_COMP_TYPE>_<COMP_TYPE>.cmd`, validates the requested macros,
runs the matching `validate<COMP_TYPE>.cmd`, applies the slave SDO script,
and cleans up temporary macros. Components that finish their own configuration
can set `ECMC_COMP_EXIT_EARLY=1` to skip the normal slave/validation/SDO
path; the loader clears the early-exit flag and still runs generic cleanup.
This is not a way to bypass validation for normal motor components.
Follow an existing matching component when
adding a new type. Keep hardware PDO definitions and panels in ecmccfg.

`GNUmakefile` installs the component and support scripts through directory
wildcards. Build/install the module with the site's normal EPICS module
tools after adding scripts; updating ecmccfg alone does not install a new
ecmccomp component. The N6 cross-repository command-capture tests are in
ecmccfg under `tests/integration/`; they do not access hardware.

## Regression tests

Run the software-level regression tests locally with Python 3:

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

The [GitHub Actions workflow](.github/workflows/component-regression.yml)
runs these tests on pushes, pull requests and manual dispatches using Python
3.12. The [tests](tests/) exercise configuration scripts, including:

- Stepper run and standby current limits, missing/invalid values and defaults.
- Servo and BLDC nominal-current scaling and maximum-current derating.
- EL7062 fan-dependent limits, per-slave isolation and older ecmccfg fallback.
- Generated current SDO values for Beckhoff, Festo, Nanotec and Technosoft
  drives, including the iPOS4808 protection conversion.
- Encoder configuration, component cleanup, early exits and SDO queue failure.

These tests check script behavior and generated configuration commands;
they do not communicate with physical drives or verify actual motor current.
Hardware commissioning and verification of motor and drive ratings remain
necessary.
