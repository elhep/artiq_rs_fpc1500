#!/usr/bin/env python3

import abc
import asyncio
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
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.connect()

        # Add readout of current settings
        self.trace_data_format = "ascii"

    def connect(self):
        self.client.connect((self.device_ip, 5555))
        print("Connected")

    def close(self):
        self.client.close()

    def _send_command(self, command):
        self.client.send(bytes(command + "\r\n", "utf-8"))
        # print("Send:", command)

    def _ask(self, command):
        assert "?" in command
        # print("Ask:", command)
        self.client.send(bytes(command + "\r\n", "utf-8"))

        header = self.client.recv(1)
        # print(header)
        header = header.decode("utf-8")
        if header == '#':
            header = self.client.recv(1).decode("utf-8")
            # Binary data
            if header == '(':
                raise Exception("R&S implementation for >= 1GB data is not supported")
            if header == '0':
                raise Exception("Indefinite implementation for >= 1GB data is not supported")
            size_remaining = int(self.client.recv(int(header)).decode("utf-8"))
            # print(size_remaining)
            answer = b''
            while size_remaining > 0:
                chunk = self.client.recv(min(size_remaining, 4096))
                answer += chunk
                size_remaining -= len(chunk)
            # Receive \n
            self.client.settimeout(0.05)
            try:
                b = self.client.recv(1)
                if b == b"\r":
                    peek_or_next = self.client.recv(1)
                    if peek_or_next not in (b"", b"\n"):
                        pass
            except socket.timeout:
                pass
            finally:
                self.client.settimeout(None)
        else:
            # ASCII data
            answer = header
            while True:
                answer += self.client.recv(4096).decode("utf-8")
                if answer[-1] == "\n":
                    break
            answer = answer.rstrip("\r\n")
        # print(answer[:min(len(answer),20)], "...", answer[-min(len(answer),20):])
        return answer

    async def reset(self):
        return self._send_command("*RST")

    async def ping(self):
        idn = self._ask("*IDN?")
        if "FPC" in idn:
            return True
        else:
            return False

    async def set_marker_to_max(self, marker):
        self._send_command(f"CALC:MARK{marker}:MAX")

    async def get_marker_x(self, marker):
        return float(self._ask(f"CALC:MARK{marker}:X?"))

    async def set_marker_x(self, marker, freq):
        self._send_command(f"CALC:MARK{marker}:X {freq}")

    async def get_marker_y(self, marker):
        return float(self._ask(f"CALC:MARK{marker}:Y?"))

    async def get_frequency_center(self):
        return float(self._ask("FREQ:CENT?"))

    async def set_frequency_center(self, frequency):
        self._send_command(f"FREQ:CENT {frequency}")
    
    async def get_frequency_span(self):
        return float(self._ask("FREQ:SPAN?"))

    async def set_frequency_span(self, frequency):
        self._send_command(f"FREQ:SPAN {frequency}")

    async def get_ref_level(self):
        self._send_command(f"UNIT:POW DBM")
        return float(self._ask("DISP:TRAC:Y:RLEV?"))

    async def set_ref_level(self, ref_level):
        self._send_command(f"UNIT:POW DBM")
        self._send_command(f"DISP:TRAC:Y:RLEV {ref_level}")

    async def set_sweep_mode(self, mode):
        "Mode: continuous or single"
        assert mode == "continuous" or mode == "single"
        if mode == "continuous":
            mode = "ON"
        else:
            mode = "OFF"
        self._send_command(f"INIT:CONT {mode}")
    
    async def sweep(self):
        "Single sweep, waits for end of sweep"
        self._send_command(f"INIT")
        self._ask("*OPC?")

    async def get_screenshot(self):
        return self._ask("DISPlay:FETCh?")

    async def set_trace_data_format(self, format):
        assert format == "float" or format == "ascii"
        if format == "float":
            self._send_command("FORM REAL,32")
        elif format == "ascii":
            self._send_command("FORM ASC")
        self.trace_data_format = format

    async def get_trace_data(self):
        data = self._ask("TRAC:DATA? TRACE1")
        if self.trace_data_format == "ascii":
            data = [float(x) for x in data.split(',')]
        elif self.trace_data_format == "float":
            data = list(unpack(f'{len(data)//4}f', data))
        return data
