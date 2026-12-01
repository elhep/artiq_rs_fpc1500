import sys

from sipyco.test.generic_rpc import GenericRPCCase

# TODO
class GenericRsFpc1500Test:
    def test_set_channel_voltage(self):
        voltage = 5e6
        channel = 3
        self.artiq_rs_fpc1500.set_channel_voltage(channel, voltage)
        self.assertEqual(voltage, self.artiq_rs_fpc1500.get_channel_voltage(channel))
        self.assertAlmostEqual(
            voltage, self.artiq_rs_fpc1500.get_channel_voltage(channel), delta=0.5
        )

    def test_set_channel_current(self):
        current = 3e6
        channel = 6
        self.artiq_rs_fpc1500.set_channel_current(channel, current)
        self.assertEqual(current, self.artiq_rs_fpc1500.get_channel_current(channel))
        self.assertAlmostEqual(
            current, self.artiq_rs_fpc1500.get_channel_current(channel), delta=0.5
        )

    def test_set_channel_on(self):
        channel_on = True
        channel = 5
        self.artiq_rs_fpc1500.set_channel_on(channel, channel_on)
        self.assertEqual(channel_on, self.artiq_rs_fpc1500.get_channel_on(channel))


class TestIsegHvPsuSim(GenericRPCCase, GenericIsegHvPsuTest):
    def setUp(self):
        GenericRPCCase.setUp(self)
        command = (
            sys.executable.replace("\\", "\\\\")
            + " -m artiq_rs_fpc1500.aqctl_artiq_rs_fpc1500"
            + " -p 3280 --simulation"
        )
        self.artiq_rs_fpc1500 = self.start_server("artiq_rs_fpc1500", command, 3280)
