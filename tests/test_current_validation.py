"""Exercise configuration scripts offline, with no IOC or EtherCAT master."""

import csv
import math
from pathlib import Path
import re
import shlex
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = {path.name: path for folder in ("drive_slaves", "encoder_slaves", "encoders", "misc", "motors", "scripts")
           for path in (ROOT / folder).rglob("*.cmd")}
GENERIC = "Motor-Generic-2Phase-Stepper"
QMOT = "Motor-QMot-4208-61-04-013-DS"


class ConfigurationError(Exception):
    pass


class Startup:
    """Interpret the small set of startup commands used by these tests."""

    def __init__(self, **macros):
        self.env = {"ecmccomp_DIR": "", "COMP_S_ID": "0", "SCRIPTEXEC": "iocshLoad"}
        self.env.update({name: str(value) for name, value in macros.items()})
        self.writes = []

    def expand(self, text):
        while match := re.search(r"\$[({]", text):
            stack = []
            split = None
            for index in range(match.start(), len(text)):
                if text[index:index + 2] in ("${", "$("):
                    stack.append("}" if text[index + 1] == "{" else ")")
                elif text[index] == stack[-1]:
                    stack.pop()
                    if not stack:
                        break
                elif text[index] == "=" and len(stack) == 1 and split is None:
                    split = index
            else:
                raise AssertionError(f"Unterminated macro: {text}")
            name = self.expand(text[match.end():split if split is not None else index])
            if name in self.env:
                value = self.env[name]
            elif split is not None:
                value = self.expand(text[split + 1:index])
            else:
                raise AssertionError(f"Unresolved macro {name}: {text}")
            text = text[:match.start()] + value + text[index + 1:]
        return text

    @staticmethod
    def calculate(expression):
        expression = re.sub(r"(?<![<>=!])=(?!=)", "==", expression).replace("^", "**")
        # The input is an expression from a tracked command file and test fixtures.
        functions = {"floor": math.floor, "ceil": math.ceil, "sqrt": math.sqrt,
                     "log": math.log, "max": max, "pow": pow}
        return eval(expression, {"__builtins__": {}}, functions)

    def run(self, script):
        for raw in SCRIPTS[script].read_text().splitlines():
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            # Expand successive command prefixes, stopping at a comment.
            while raw.startswith("${"):
                prefix, rest = raw.split("}", 1)
                raw = (self.expand(prefix + "}") + rest).lstrip()
                if raw.startswith("#"):
                    break
            if raw.startswith("#"):
                continue
            line = self.expand(raw).strip().split(" #", 1)[0].rstrip()
            if line == "ecmcExit":
                raise ConfigurationError("ecmcExit")
            if line.startswith("<"):
                self.run(line[1:].strip())
                continue
            if line.startswith("iocshLoad "):
                args = shlex.split(line)
                if args[1] != "Festo-CMMT-ST_ReInit.cmd":
                    self.run(args[1])
                continue
            if line.startswith("ecmcConfig"):
                self.writes.append(shlex.split(line)[1])
                continue
            if line.startswith("ecmcFileExist"):
                continue
            if line.startswith("epicsEnvUnset "):
                self.env.pop(line.split()[1], None)
                continue

            parsed = re.fullmatch(r"(\w+)\((.*)\)", line)
            if parsed is None:
                raise AssertionError(f"Unexpected command: {line}")
            command, args = parsed.groups()
            args = [arg.strip() for arg in next(csv.reader([args], skipinitialspace=True))] if args else []
            if command == "epicsEnvSet":
                self.env[args[0]] = args[1]
            elif command == "epicsEnvUnset":
                self.env.pop(args[0], None)
            elif command == "ecmcEpicsEnvSetCalcTernary":
                try:
                    result = self.calculate(args[1])
                except (SyntaxError, NameError):
                    continue  # ECMC leaves the destination unset on compile errors.
                self.env[args[0]] = args[2] if result else args[3]
            elif command == "ecmcEpicsEnvSetCalc":
                fmt = {"%lf": "%f"}.get(args[2], args[2]) if len(args) == 3 else "%d"
                value = self.calculate(args[1])
                self.env[args[0]] = fmt % (int(value) if fmt.endswith(("x", "d")) else value)
            elif command == "ecmcIf":
                result = self.calculate(args[0])
                self.env["IF_TRUE"] = "" if result else "#-"
                self.env["IF_FALSE"] = "#-" if result else ""
            elif command == "ecmcEndIf":
                self.env.pop("IF_TRUE", None)
                self.env.pop("IF_FALSE", None)
            elif command == "ecmcExit":
                raise ConfigurationError(args[0])
            else:
                raise AssertionError(f"Unexpected command: {line}")

    def component(self, motor, drive):
        self.run(motor + ".cmd")
        kind = self.env["COMP_TYPE"]
        self.run(f"{drive}_{kind}.cmd")
        self.run("validateGeneric.cmd")
        self.run(f"validate{kind}.cmd")
        self.run(f"{self.env['SLAVE_SCRIPT']}_{kind}.cmd")

    def cleanup(self):
        self.run(f"cleanup{self.env['COMP_TYPE']}.cmd")
        self.run("cleanupGeneric.cmd")


class CurrentValidationTests(unittest.TestCase):
    def reject(self, startup, motor, drive, message):
        count = len(startup.writes)
        with self.assertRaisesRegex(ConfigurationError, message):
            startup.component(motor, drive)
        self.assertEqual(len(startup.writes), count)

    def test_apply_component_requires_comp(self):
        startup = Startup()
        with self.assertRaisesRegex(ConfigurationError, "COMP is required"):
            startup.run("applyComponent.cmd")
        self.assertEqual(startup.writes, [])

    def test_apply_component_early_exit_cleans_up(self):
        startup = Startup(COMP="Generic-Ch-Not-Used", COMP_S_ID=7, CH_ID=2)
        startup.run("applyComponent.cmd")
        self.assertEqual(startup.writes, ["Cfg.EcSetSlaveSDOSettingsDone(7,2,1)"])
        for macro in ("COMP_TYPE", "COMP_S_ID", "CH_ID", "ECMC_COMP_EXIT_EARLY",
                      "APPLY_COMPONENT_CONTINUE"):
            self.assertNotIn(macro, startup.env)

        startup.env["COMP"] = GENERIC
        with self.assertRaisesRegex(ConfigurationError, "EC_COMP_TYPE is required"):
            startup.run("applyComponent.cmd")

    def test_step_direction_checks_resolution_before_division(self):
        startup = Startup(FREQ_RES=0)
        with self.assertRaisesRegex(ConfigurationError, "FREQ_RES"):
            startup.run("EL252X_SDOS_STEP_DIR.cmd")
        self.assertEqual(startup.writes, [])

    def test_ipos_gain_conversion_handles_zero(self):
        for gain, expected_mantissa, expected_exponent in (
            (0, "0000", "0000"), (2, "7fff", "0001"),
        ):
            with self.subTest(gain=gain):
                startup = Startup(IN_VAL=gain)
                startup.run("IPOSXXXX_recalc_data_log_format.cmd")
                self.assertEqual(startup.env["IPOS_OUT_VAL"], expected_mantissa)
                self.assertEqual(startup.env["IPOS_OUT_EXP"], expected_exponent)
        with self.assertRaisesRegex(ConfigurationError, "IN_VAL"):
            Startup().run("IPOSXXXX_recalc_data_log_format.cmd")
        self.reject(Startup(I_MAX_MA=2000, I_STDBY_MA=0), GENERIC, "IPOS4808", "CURR_KP")

    def test_default_stepper_macros(self):
        startup = Startup()
        startup.component("Motor-OrientalMotor-PK267JB-Series", "EL7037")
        self.assertIn("Cfg.EcAddSdo(0,0x8010,0x1,1500,2)", startup.writes)
        self.assertIn("Cfg.EcAddSdo(0,0x8010,0x2,600,2)", startup.writes)
        self.assertEqual(startup.env["MOT_I_MAX_MA"], "2000")

    def test_missing_and_invalid_stepper_values(self):
        for run, standby, message in (
            (None, 0, "I_MAX_MA"), (0, 0, "I_MAX_MA"), (-1, 0, "I_MAX_MA"),
            ("", 0, "I_MAX_MA"), ("invalid", 0, "I_MAX_MA"), (0.5, 0, "I_MAX_MA"),
            (1000, None, "I_STDBY_MA"), (1000, -1, "I_STDBY_MA"),
            (1000, 1001, "exceeds run current"),
        ):
            with self.subTest(run=run, standby=standby):
                macros = {name: value for name, value in
                          (("I_MAX_MA", run), ("I_STDBY_MA", standby)) if value is not None}
                self.reject(Startup(**macros), GENERIC, "N6", message)

    def test_stepper_drive_limits(self):
        for drive, limit in (("EL7031", 1500), ("EL7037", 1500), ("EL7041", 5000),
                             ("EL7047", 5000), ("EP7041-3102", 5000), ("N6", 6000),
                             ("Festo-CMMT-ST", 8000), ("IPOS4808", 8000)):
            with self.subTest(drive=drive):
                self.reject(Startup(I_MAX_MA=limit + 1, I_STDBY_MA=0),
                            GENERIC, drive, "drive limit")

    def test_el7062_fan_boundaries_and_older_ecmccfg(self):
        for fan, limit in ((None, 5000), (0, 5000), (1, 6000)):
            for increment in (0, 1):
                with self.subTest(fan=fan, increment=increment):
                    startup = Startup(I_MAX_MA=limit + increment, I_STDBY_MA=0,
                                      R_COIL_MOHM=1200, L_COIL_UH=1770,
                                      FAN=1, ECMC_EC_SLAVE_NUM=5, COMP_S_ID=7)
                    if fan is not None:
                        startup.env["ECMC_S7_EL7062_FAN"] = str(fan)
                    if increment:
                        self.reject(startup, GENERIC, "EL7062", "drive limit")
                    else:
                        startup.component(GENERIC, "EL7062")
                        self.assertIn(f"Cfg.EcAddSdo(7,0x8011,0x34,{limit},4)", startup.writes)
                        self.assertIn("Cfg.EcAddSdo(7,0x8010,0x72,0,2)", startup.writes)

    def test_mixed_el7062_slaves_and_cleanup(self):
        startup = Startup(ECMC_S2_EL7062_FAN=1, ECMC_S3_EL7062_FAN=0)
        for slave, channel, current in ((2, 2, 6000), (3, 1, 5000), (2, 1, 6000)):
            startup.env.update(COMP_S_ID=str(slave), CH_ID=str(channel),
                               I_MAX_MA=str(current), I_STDBY_MA="1000",
                               R_COIL_MOHM="1200", L_COIL_UH="1770")
            startup.component(GENERIC, "EL7062")
            sdo_index = "0x8111" if channel == 2 else "0x8011"
            self.assertIn(f"Cfg.EcAddSdo({slave},{sdo_index},0x34,{current},4)", startup.writes)
            startup.cleanup()
            for name in ("DRV_I_MAX_MA", "I_MAX_MA", "I_MAX_MA_VALID", "I_STDBY_MA",
                         "I_STDBY_MA_VALID", "STDBY_CURR_PPK", "SDO_INDEX", "CH_ID_X"):
                self.assertNotIn(name, startup.env)
            self.assertEqual(startup.env["ECMC_S2_EL7062_FAN"], "1")
            self.assertEqual(startup.env["ECMC_S3_EL7062_FAN"], "0")

    def test_missing_coil_data_and_invalid_channel(self):
        self.reject(Startup(I_MAX_MA=5000, I_STDBY_MA=0), GENERIC, "EL7062", "R_COIL_MOHM")
        self.reject(Startup(I_MAX_MA=5000, I_STDBY_MA=0, R_COIL_MOHM=100),
                    GENERIC, "EL7062", "L_COIL_UH")
        self.reject(Startup(CH_ID=0), GENERIC, "EL7062", "CH_ID")

    def test_n6_standby_value_and_optional_macros(self):
        for standby, per_mille in ((0, 0), (1800, 300), (6000, 1000)):
            with self.subTest(standby=standby):
                startup = Startup(I_MAX_MA=6000, I_STDBY_MA=standby)
                startup.component(GENERIC, "N6")
                self.assertIn("Cfg.EcAddSdo(0,0x6075,0x00,6000,4)", startup.writes)
                self.assertIn(f"Cfg.EcAddSdo(0,0x3219,0x03,{per_mille},2)", startup.writes)

    def test_n6_pole_pair_count(self):
        for steps, pairs in ((200, 50), (400, 100), (262140, 65535)):
            with self.subTest(steps=steps):
                startup = Startup(I_MAX_MA=1000, I_STDBY_MA=100, STEPS=steps)
                startup.component(GENERIC, "N6")
                self.assertIn(f"Cfg.EcAddSdo(0,0x2030,0x00,{pairs},2)", startup.writes)
        for steps in (0, 201, 262144):
            with self.subTest(steps=steps):
                self.reject(Startup(I_MAX_MA=1000, I_STDBY_MA=100, STEPS=steps),
                            GENERIC, "N6", "N6 STEPS")

    def test_festo_current_scaling(self):
        for standby, rms, fraction in ((0, "0.000000", "0.000000"),
                                       (1000, "0.707107", "0.250000")):
            with self.subTest(standby=standby):
                startup = Startup(I_MAX_MA=4000, I_STDBY_MA=standby,
                                  R_COIL_MOHM=1000, L_COIL_UH=1000)
                startup.component(GENERIC, "Festo-CMMT-ST")
                self.assertIn("Cfg.EcAddSdoDT(0,0x216C,0x4,2.828427,F32)", startup.writes)
                self.assertIn(f"Cfg.EcAddSdoDT(0,0x216C,0x14,{rms},F32)", startup.writes)
                self.assertIn(f"Cfg.EcAddSdoDT(0,0x219C,0x17,{fraction},F32)", startup.writes)

    def test_servo_derating_preserves_nominal_current(self):
        startup = Startup(I_MAX_MA=2500)
        startup.component("Motor-Beckhoff-AM8112-XFX1", "EL7211_OCT")
        self.assertIn("Cfg.EcAddSdo(0,0x8011,0x11,2500,4)", startup.writes)
        self.assertIn("Cfg.EcAddSdo(0,0x8011,0x12,4500,4)", startup.writes)
        self.assertEqual(startup.env["MOT_I_MAX_MA"], "16500")
        startup.cleanup()
        self.assertNotIn("I_NOM_MA_VALID", startup.env)

    def test_servo_current_limits_and_compatibility(self):
        self.reject(Startup(I_MAX_MA=9001), "Motor-Beckhoff-AM8112-XFX1", "EL7211_OCT",
                    "drive maximum")
        self.reject(Startup(I_MAX_MA=0), "Motor-Beckhoff-AM8112-XFX1", "EL7211_OCT",
                    "positive integer")

    def test_existing_motor_pairing_and_nominal_override(self):
        for macros, maximum, nominal in (
            ({}, 9000, 4650), ({"I_MAX_MA": 4400}, 4400, 4650),
            ({"I_NOM_MA": 4500}, 9000, 4500),
        ):
            with self.subTest(macros=macros):
                startup = Startup(**macros)
                startup.component("Motor-Beckhoff-AM8113-XFX1", "EL7211_OCT")
                self.assertIn(f"Cfg.EcAddSdo(0,0x8011,0x11,{maximum},4)", startup.writes)
                self.assertIn(f"Cfg.EcAddSdo(0,0x8011,0x12,{nominal},4)", startup.writes)

    def test_bldc_nameplate_and_inductance(self):
        startup = Startup()
        startup.component(QMOT, "EL7411")
        for value in ("0x11,9000,4", "0x12,3470,4", "0x19,120,2", "0x30,720,4",
                      "0x2F,24000,4"):
            self.assertIn(f"Cfg.EcAddSdo(0,0x8011,{value})", startup.writes)
        self.assertEqual(startup.env["MOT_I_MAX_MA"], "10600")
        startup.cleanup()
        for name in ("MOT_I_NOM_MA", "MOT_L_COIL", "BLDC_L_COIL_SDO", "MOT_R_COIL_MOHM",
                     "MOT_VELO_LIM", "MOT_U_NOM_MV"):
            self.assertNotIn(name, startup.env)

    def test_el7411_maximum_and_nominal_override_are_independent(self):
        for macros, nominal in (({}, 3470), ({"I_NOM_MA": 3000}, 3000)):
            with self.subTest(macros=macros):
                startup = Startup(I_MAX_MA=2500, **macros)
                startup.component(QMOT, "EL7411")
                self.assertIn("Cfg.EcAddSdo(0,0x8011,0x11,2500,4)", startup.writes)
                self.assertIn(f"Cfg.EcAddSdo(0,0x8011,0x12,{nominal},4)", startup.writes)
                self.assertEqual(startup.env["MOT_I_NOM_MA"], "3470")

    def test_bldc_supports_legacy_microhenries_and_requires_motor_data(self):
        startup = Startup()
        startup.run(QMOT + ".cmd")
        startup.run("EL7411_BLDC.cmd")
        del startup.env["MOT_L_COIL"]
        with self.assertRaisesRegex(ConfigurationError, "winding inductance"):
            startup.run("validateBLDC.cmd")
        startup.env["MOT_L_COIL_UH"] = "1500"
        startup.run("validateBLDC.cmd")
        self.assertEqual(startup.env["BLDC_L_COIL_SDO"], "150")
        del startup.env["MOT_R_COIL_MOHM"]
        with self.assertRaisesRegex(ConfigurationError, "MOT_R_COIL_MOHM"):
            startup.run("validateBLDC.cmd")
        self.assertEqual(startup.writes, [])


    def test_ipos_protection_register_and_current_values(self):
        # Exercise the actual protection block with a captured memory-write
        # helper, independently of the external ECMCCFG installation.
        script = SCRIPTS["IPOS4808_SDOS_2PH_STEPPER.cmd"].read_text()
        block = script.split("#- ############ Max Current protection:", 1)[1]
        block = block.split("#- ############ Speed controller:", 1)[0]
        for current, expected in ((500, "04cc"), (1000, "0999"),
                                  (2000, "1332"), (3000, "1ccb"),
                                  (8000, "4cc8")):
            with self.subTest(current=current):
                startup = Startup(I_MAX_MA_VALID=current, ecmccfg_DIR="")
                startup.env["ECMC_TECHNOSOFT_CFG_HEX"] = "0084"
                writes = []
                for raw in block.splitlines():
                    line = raw.strip()
                    if not line or line.startswith("#"):
                        continue
                    line = startup.expand(line)
                    if line.startswith("iocshLoad "):
                        self.assertEqual(line, "iocshLoad technosoftWriteGenericCfg.cmd")
                        writes.append((startup.env["ECMC_TECHNOSOFT_ADR_HEX"],
                                       startup.env["ECMC_TECHNOSOFT_CFG_HEX"],
                                       startup.env["ECMC_TECHNOSOFT_DATA_HEX"]))
                    elif line.startswith("ecmcEpicsEnvSetCalc("):
                        args = next(csv.reader([line.split("(", 1)[1][:-1]],
                                               skipinitialspace=True))
                        startup.env[args[0]] = args[2] % int(startup.calculate(args[1]))
                    elif line.startswith("epicsEnvSet("):
                        args = shlex.split(line[len("epicsEnvSet("):-1])
                        self.assertEqual(len(args), 2)
                        startup.env[args[0]] = args[1]
                    elif line.startswith("epicsEnvUnset("):
                        startup.env.pop(line[len("epicsEnvUnset("):-1], None)
                    else:
                        self.fail("Unexpected protection command: " + line)
                self.assertEqual(writes, [("0297", "0084", expected)])


    def test_el704x_current_writes_and_cleanup(self):
        startup = Startup()
        for drive, slave, run, standby in (
            ("EL7041", 4, 1234, 321),
            ("EL7047", 7, 2100, 0),
            ("EP7041-3102", 9, 1500, 600),
            ("EL7031", 12, 1000, 100),
        ):
            with self.subTest(drive=drive):
                startup.env.update(COMP_S_ID=str(slave), I_MAX_MA=str(run),
                                   I_STDBY_MA=str(standby), R_COIL_MOHM="1200",
                                   L_COIL_UH="2000")
                start = len(startup.writes)
                startup.component(GENERIC, drive)
                writes = startup.writes[start:]
                self.assertEqual([w for w in writes if "0x8010,0x1," in w],
                                 [f"Cfg.EcAddSdo({slave},0x8010,0x1,{run},2)"])
                self.assertEqual([w for w in writes if "0x8010,0x2," in w],
                                 [f"Cfg.EcAddSdo({slave},0x8010,0x2,{standby},2)"])
                self.assertEqual(writes[-1], f"Cfg.EcSetSlaveSDOSettingsDone({slave},1,1)")
                startup.cleanup()
                for name in ("I_MAX_MA", "I_STDBY_MA", "I_MAX_MA_VALID", "I_STDBY_MA_VALID"):
                    self.assertNotIn(name, startup.env)

    def test_el7062_noninteger_standby_ratio(self):
        for channel, motor_index, drive_index in ((1, "0x8011", "0x8010"),
                                                   (2, "0x8111", "0x8110")):
            startup = Startup(COMP_S_ID=8, CH_ID=channel, I_MAX_MA=3000,
                              I_STDBY_MA=1000, R_COIL_MOHM=1200, L_COIL_UH=2000)
            startup.component(GENERIC, "EL7062")
            for index, sub, value, size in ((motor_index, "0x12", 3000, 4),
                                             (motor_index, "0x34", 3000, 4),
                                             (drive_index, "0x72", 333, 2)):
                self.assertIn(f"Cfg.EcAddSdo(8,{index},{sub},{value},{size})", startup.writes)

    def test_mo7221_current_writes(self):
        startup = Startup(COMP_S_ID=6, I_MAX_MA=2500)
        startup.component("Motor-Beckhoff-AM8112-XFX1", "MO7221_OCT")
        self.assertIn("Cfg.EcAddSdo(6,0x8011,0x11,2500,4)", startup.writes)
        self.assertIn("Cfg.EcAddSdo(6,0x8011,0x12,4500,4)", startup.writes)
        self.assertFalse(any("0x8010,0x19," in w for w in startup.writes))

    def test_festo_all_current_objects(self):
        startup = Startup(COMP_S_ID=6, I_MAX_MA=4000, I_STDBY_MA=1000,
                          R_COIL_MOHM=1000, L_COIL_UH=1000)
        startup.component(GENERIC, "Festo-CMMT-ST")
        for index, sub, value in (("0x216C", "0x4", "2.828427"),
                                  ("0x2162", "0x5", "2.828427"),
                                  ("0x216C", "0x5", "2.828427"),
                                  ("0x219C", "0x2", "2.828427"),
                                  ("0x216C", "0x14", "0.707107"),
                                  ("0x219C", "0x17", "0.250000")):
            self.assertIn(f"Cfg.EcAddSdoDT(6,{index},{sub},{value},F32)", startup.writes)

    def test_ipos_operating_current_writes(self):
        # Execute the actual operating-current block, without external helper.
        script = SCRIPTS["IPOS4808_SDOS_2PH_STEPPER.cmd"].read_text()
        block = script.split("#- Stepper current in open loop configuration", 1)[1]
        block = block.splitlines()[1:]
        for run, standby, expected_run, expected_standby in (
            (1000, 0, 1638, 0), (3000, 200, 4914, 327), (8000, 800, 13104, 1310)):
            startup = Startup(I_MAX_MA_VALID=run, I_STDBY_MA_VALID=standby,
                              ECMC_EC_SLAVE_NUM=7, COMP_S_ID=7)
            for raw in block:
                if not raw.strip() or raw.lstrip().startswith("#"):
                    continue
                line = startup.expand(raw).strip()
                if line.startswith("ecmcEpicsEnvSetCalc("):
                    args = next(csv.reader([line.split("(", 1)[1][:-1]]))
                    startup.env[args[0]] = args[2] % int(startup.calculate(args[1]))
                elif line.startswith("ecmcConfigOrDie "):
                    startup.writes.append(shlex.split(line)[1])
                elif line.startswith("epicsEnvUnset("):
                    startup.env.pop(line[len("epicsEnvUnset("):-1], None)
                else:
                    self.fail("Unexpected current command: " + line)
            self.assertEqual(startup.writes, [
                f"Cfg.EcAddSdo(7,0x2025,0x0,{expected_run},2)",
                f"Cfg.EcAddSdo(7,0x2026,0x0,{expected_standby},2)",
            ])

    def test_encoder_mode_and_channel(self):
        for kind, component, mode in (("SSI_ENC", "Encoder-Generic-SSI", 1),
                                      ("BISS_C_ENC", "Encoder-Generic-BISS-C", 0)):
            for channel, index in ((1, "0x8008"), (2, "0x8018")):
                with self.subTest(kind=kind, channel=channel):
                    startup = Startup(COMP_S_ID=5, CH_ID=channel, ST_BITS=24)
                    startup.component(component, "EL5042")
                    self.assertIn(f"Cfg.EcAddSdo(5,{index},0x18,{mode},1)", startup.writes)
                    self.assertIn(f"Cfg.EcAddSdo(5,{index},0x16,24,1)", startup.writes)
                    self.assertFalse(any("0x12," in w for w in startup.writes))

    def test_incremental_encoder_touchprobes(self):
        for channel, index, probe in ((1, "0x8008", "0x8001"),
                                       (2, "0x8108", "0x8101")):
            startup = Startup(COMP_S_ID=9, CH_ID=channel, ST_ENC_RES=2048,
                              TP1_TRG="TPBI", TP2_TRG="INDEX")
            startup.run("EL7062_SDOS_INC_ENC.cmd")
            self.assertIn(f"Cfg.EcAddSdo(9,{index},0x13,2048,4)", startup.writes)
            self.assertIn(f"Cfg.EcAddSdo(9,{probe},0x11,1,2)", startup.writes)
            self.assertIn(f"Cfg.EcAddSdo(9,{probe},0x12,5,2)", startup.writes)

    def test_early_exit_default_and_explicit_slave(self):
        for explicit, expected in ((None, 4), (7, 7)):
            startup = Startup(COMP="Generic-Ch-Not-Used", ECMC_EC_SLAVE_NUM=4)
            if explicit is None:
                del startup.env["COMP_S_ID"]
            else:
                startup.env["COMP_S_ID"] = str(explicit)
            startup.run("applyComponent.cmd")
            self.assertEqual(startup.writes, [f"Cfg.EcSetSlaveSDOSettingsDone({expected},1,1)"])


if __name__ == "__main__":
    unittest.main()
