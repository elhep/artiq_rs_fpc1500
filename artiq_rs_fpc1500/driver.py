#!/usr/bin/env python3

import abc
import logging
import socket
from struct import unpack
import numpy as np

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
    def reset(self):
        pass

    @abc.abstractmethod
    def ping(self):
        pass

    @abc.abstractmethod
    def set_marker_x(self, marker, freq):
        pass

    @abc.abstractmethod
    def set_marker_to_max(self, marker):
        pass

    @abc.abstractmethod
    def get_marker_x(self, marker):
        pass

    @abc.abstractmethod
    def get_marker_y(self, marker):
        pass

    @abc.abstractmethod
    def get_frequency_center(self):
        pass

    @abc.abstractmethod
    def set_frequency_center(self, frequency):
        pass
    
    @abc.abstractmethod
    def get_frequency_span(self):
        pass

    @abc.abstractmethod
    def set_frequency_span(self, frequency):
        pass

    @abc.abstractmethod
    def get_ref_level(self):
        pass

    @abc.abstractmethod
    def set_ref_level(self, ref_level):
        pass

    @abc.abstractmethod
    def set_sweep_mode(self, mode):
        pass

    @abc.abstractmethod
    def sweep(self):
        pass

    @abc.abstractmethod
    def get_screenshot(self):
        pass

    @abc.abstractmethod
    def set_trace_data_format_ascii(self):
        pass

    @abc.abstractmethod
    def set_trace_data_format_float(self):
        pass

    @abc.abstractmethod
    def get_trace_data(self):
        pass


class ArtiqRsFpc1500(ArtiqRsFpc1500Interface):
    def __init__(self, device_ip):
        self.device_ip = device_ip
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.connect()

        # Add readout of current settings
        self.trace_data_format = "ascii"

    def connect(self):
        self.client.connect((self.device_ip, 5555))

    def close(self):
        self.client.close()

    def _send_command(self, command):
        self.client.send(bytes(command + "\r\n", "utf-8"))

    def _ask(self, command):
        assert "?" in command
        self.client.send(bytes(command + "\r\n", "utf-8"))

        header = self.client.recv(2).decode("utf-8")
        # print(header)
        if header[0] == '#':
            # Binary data
            if header[1] == '(':
                raise Exception("R&S implementation for >= 1GB data is not supported")
            if header[1] == '0':
                raise Exception("Indefinite implementation for >= 1GB data is not supported")
            size_remaining = int(self.client.recv(int(header[1])).decode("utf-8"))
            # print(size_remaining)
            answer = b''
            while size_remaining > 0:
                chunk = self.client.recv(min(size_remaining, 4096))
                answer += chunk
                size_remaining -= len(chunk)
        else:
            # ASCII data
            answer = header
            while True:
                answer += self.client.recv(4096).decode("utf-8")
                if answer[-1] == "\n":
                    break
            answer = answer[:-1]
        # print(answer)
        return answer

    def reset(self):
        return self._send_command("*RST")

    def ping(self):
        idn = self._ask("*IDN?")
        if "FPC" in idn:
            return True
        else:
            return False

    def set_marker_to_max(self, marker):
        self._send_command(f"CALC:MARK{marker}:MAX")

    def get_marker_x(self, marker):
        return float(self._ask(f"CALC:MARK{marker}:X?"))

    def set_marker_x(self, marker, freq):
        self._send_command(f"CALC:MARK{marker}:X {freq}")

    def get_marker_y(self, marker):
        return float(self._ask(f"CALC:MARK{marker}:Y?"))

    def get_frequency_center(self):
        return float(self._ask("FREQ:CENT?"))

    def set_frequency_center(self, frequency):
        self._send_command(f"FREQ:CENT {frequency}")
    
    def get_frequency_span(self):
        return float(self._ask("FREQ:SPAN?"))

    def set_frequency_span(self, frequency):
        self._send_command(f"FREQ:SPAN {frequency}")

    def get_ref_level(self):
        self._send_command(f"UNIT:POW DBM")
        return float(self._ask("DISP:TRAC:Y:RLEV?"))

    def set_ref_level(self, ref_level):
        self._send_command(f"UNIT:POW DBM")
        self._send_command(f"DISP:TRAC:Y:RLEV {ref_level}")

    def set_sweep_mode(self, mode):
        "Mode: continuous or single"
        assert mode == "continuous" or mode == "single"
        if mode == "continuous":
            mode = "ON"
        else:
            mode = "OFF"
        self._send_command(f"INIT:CONT {mode}")
    
    def sweep(self):
        "Single sweep, waits for end of sweep"
        self._send_command(f"INIT;*WAI")

    def get_screenshot(self):
        return self._ask("DISPlay:FETCh?")

    def set_trace_data_format_ascii(self):
        self._send_command("FORM ASC")
        self.trace_data_format = "ascii"

    def set_trace_data_format_float(self):
        self._send_command("FORM REAL,32")
        self.trace_data_format = "float"

    def get_trace_data(self):
        data = self._ask("TRAC:DATA? TRACE1")
        if self.trace_data_format == "ascii":
            data = [float(x) for x in data.split(',')]
        elif self.trace_data_format == "float":
            data = list(unpack(f'{len(data)//4}f', data))
        return data
