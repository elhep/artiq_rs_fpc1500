#!/usr/bin/env python3

import abc
import logging
import pyvisa


class ArtiqRsFpc1500Interface(abc.ABC):
    @abc.abstractmethod
    def __init__(self, device_ip):
        pass

    @abc.abstractmethod
    def connect(self):
        pass

    @abc.abstractmethod
    def close(self):
        pass

    @abc.abstractmethod
    async def reset(self):
        pass

    @abc.abstractmethod
    async def ping(self):
        pass

    @abc.abstractmethod
    async def set_marker_x(self, marker, freq):
        pass

    @abc.abstractmethod
    async def set_marker_to_max(self, marker):
        pass

    @abc.abstractmethod
    async def get_marker_x(self, marker):
        pass

    @abc.abstractmethod
    async def get_marker_y(self, marker):
        pass

    @abc.abstractmethod
    async def get_frequency_center(self):
        pass

    @abc.abstractmethod
    async def set_frequency_center(self, frequency):
        pass
    
    @abc.abstractmethod
    async def get_frequency_span(self):
        pass

    @abc.abstractmethod
    async def set_frequency_span(self, frequency):
        pass

    @abc.abstractmethod
    async def get_ref_level(self):
        pass

    @abc.abstractmethod
    async def set_ref_level(self, ref_level):
        pass

    @abc.abstractmethod
    async def set_sweep_mode(self, mode):
        pass

    @abc.abstractmethod
    async def sweep(self):
        pass

    @abc.abstractmethod
    async def get_screenshot(self):
        pass

    @abc.abstractmethod
    async def set_trace_data_format(self, format):
        pass

    @abc.abstractmethod
    async def get_trace_data(self):
        pass


class ArtiqRsFpc1500(ArtiqRsFpc1500Interface):
    def __init__(self, device_ip):
        self.device_ip = device_ip
        self.rm = pyvisa.ResourceManager()
        self.client = None

        # Add readout of current settings
        self._trace_data_format = "ascii"

        self.connect()

    def connect(self):
        self.client = self.rm.open_resource(
            f"TCPIP::{self.device_ip}::inst0::INSTR",
            timeout=30000,
            write_termination="\n",
            chunk_size=1_000_000,
        )
        logging.info("Connected to %s", self.device_ip)

    def close(self):
        if self.client is None:
            return
        client = self.client
        self.client = None
        try:
            client.close()
        except Exception as e:
            logging.debug(
                "Ignoring error while closing connection to %s: %s",
                self.device_ip, e,
            )

    async def reset(self):
        self._trace_data_format = "ascii"
        self.client.write("*RST")

    async def ping(self):
        idn = self.client.query("*IDN?")
        return "FPC" in idn

    async def set_marker_to_max(self, marker):
        self.client.write(f"CALC:MARK{marker}:MAX")

    async def get_marker_x(self, marker):
        return float(self.client.query(f"CALC:MARK{marker}:X?"))

    async def set_marker_x(self, marker, freq):
        self.client.write(f"CALC:MARK{marker}:X {freq}")

    async def get_marker_y(self, marker):
        return float(self.client.query(f"CALC:MARK{marker}:Y?"))

    async def get_frequency_center(self):
        return float(self.client.query("FREQ:CENT?"))

    async def set_frequency_center(self, frequency):
        self.client.write(f"FREQ:CENT {frequency}")
    
    async def get_frequency_span(self):
        return float(self.client.query("FREQ:SPAN?"))

    async def set_frequency_span(self, frequency):
        self.client.write(f"FREQ:SPAN {frequency}")

    async def get_ref_level(self):
        self.client.write(f"UNIT:POW DBM")
        return float(self.client.query("DISP:TRAC:Y:RLEV?"))

    async def set_ref_level(self, ref_level):
        self.client.write(f"UNIT:POW DBM")
        self.client.write(f"DISP:TRAC:Y:RLEV {ref_level}")

    async def set_sweep_mode(self, mode):
        "Mode: continuous or single"
        assert mode == "continuous" or mode == "single"
        if mode == "continuous":
            mode = "ON"
        else:
            mode = "OFF"
        self.client.write(f"INIT:CONT {mode}")

    async def get_sweep_mode(self):
        mode = self.client.query("INIT:CONT?").strip()
        return "continuous" if mode == "1" else "single"
    
    async def sweep(self):
        "Single sweep, waits for end of sweep"
        self.client.write(f"INIT")
        self.client.query("*OPC?")

    async def get_screenshot(self):
        return self.client.query_binary_values("DISPlay:FETCh?", datatype="s", container=bytes)

    async def set_trace_data_format(self, format):
        assert format == "float" or format == "ascii"
        if format == "float":
            self.client.write("FORM REAL,32")
        elif format == "ascii":
            self.client.write("FORM ASC")
        self._trace_data_format = format

    async def get_trace_data(self):
        if self._trace_data_format == "ascii":
            data = self.client.query("TRAC:DATA? TRACE1")
            return [float(x) for x in data.split(",")]
        elif self._trace_data_format == "float":
            data = self.client.query_binary_values("TRAC:DATA? TRACE1", datatype="f")
            return data
        else:
            return None
