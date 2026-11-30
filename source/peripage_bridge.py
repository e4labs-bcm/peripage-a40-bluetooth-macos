#!/usr/bin/env python3

import logging
import os
import signal
import socket
import sys
import time
from pathlib import Path

import IOBluetooth
import objc
from Foundation import NSDate, NSObject, NSRunLoop


ADDRESS = os.environ.get("PERIPAGE_BLUETOOTH_ADDRESS")
HOST = "127.0.0.1"
PORT = 9101
LOG_PATH = Path.home() / "Library" / "Logs" / "peripage-bridge.log"
LAST_JOB_PATH = Path.home() / "Library" / "Logs" / "peripage-last-job.bin"
RESET = bytes.fromhex("10fffe01000000000000000000000000")
RASTER_PREFIX = bytes.fromhex("1d7630")
# Embora o campo de altura tenha 16 bits, o firmware Bluetooth da A40 só
# processa blocos de até 255 linhas de forma confiável.
RASTER_CHUNK_ROWS = 255
TRANSIENT_WRITE_ERRORS = {0xE00002D6, 0xE00002E7, 0xE00002ED}
# Use o MTU integral. Assim, linhas menores que o MTU permanecem em uma única
# escrita RFCOMM; alguns firmwares da PeriPage tratam a fronteira da escrita
# como parte do enquadramento do raster.
RFCOMM_PACKET_SIZE = 0xFFFF
PACKET_DELAY = 0.0
ROW_DELAY = 0.0
CHUNK_DELAY = 0.0
DARKNESS_HIGH = bytes.fromhex("10ff100002")
DARKNESS_MEDIUM = bytes.fromhex("10ff100001")
TRAILING_BLANK_ROWS = 80


def find_peripage_address(configured_address=None) -> str:
    if configured_address:
        return configured_address.replace(":", "-")

    candidates = []
    for device in IOBluetooth.IOBluetoothDevice.pairedDevices() or []:
        name = str(device.name() or "")
        normalized_name = name.lower().replace(" ", "").replace("_", "")
        if "peripage" in normalized_name or "a40" in normalized_name:
            candidates.append((name, str(device.addressString())))

    if not candidates:
        raise RuntimeError(
            "Nenhuma PeriPage A40 pareada foi encontrada nas configurações Bluetooth"
        )

    candidates.sort(key=lambda item: ("a40" not in item[0].lower(), item[0]))
    name, address = candidates[0]
    logging.info("Impressora Bluetooth detectada: %s (%s)", name, address)
    return address.replace(":", "-")


class RFCOMMDelegate(NSObject):
    def init(self):
        self = objc.super(RFCOMMDelegate, self).init()
        if self is not None:
            self.open_status = None
        return self

    def rfcommChannelOpenComplete_status_(self, channel, status):
        self.open_status = status


def run_loop_until(condition, timeout: float) -> None:
    deadline = time.monotonic() + timeout
    run_loop = NSRunLoop.currentRunLoop()
    while not condition() and time.monotonic() < deadline:
        run_loop.runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(0.05))


class PeriPageConnection:
    def __init__(self, address: str):
        self.address = find_peripage_address(address)
        self.device = None
        self.channel = None
        self.delegate = None
        self.mtu = 0

    def __enter__(self):
        self.device = IOBluetooth.IOBluetoothDevice.deviceWithAddressString_(self.address)
        if self.device is None:
            raise RuntimeError(f"Dispositivo Bluetooth não encontrado: {self.address}")

        result = 0
        for attempt in range(1, 6):
            self.device.closeConnection()
            time.sleep(1)
            result = self.device.openConnection()
            if result == 0 or self.device.isConnected():
                break
            logging.warning(
                "Tentativa Bluetooth %d/5 falhou: 0x%08x",
                attempt,
                result & 0xFFFFFFFF,
            )
            time.sleep(attempt)
        else:
            raise RuntimeError(f"Falha Bluetooth: 0x{result & 0xFFFFFFFF:08x}")

        for channel_attempt in range(1, 4):
            self.delegate = RFCOMMDelegate.alloc().init()
            result, self.channel = (
                self.device.openRFCOMMChannelAsync_withChannelID_delegate_(
                    None, 1, self.delegate
                )
            )
            if result == 0:
                run_loop_until(lambda: self.delegate.open_status is not None, 10)
                if self.delegate.open_status == 0 and self.channel.isOpen():
                    break
            if self.channel is not None and self.channel.isOpen():
                self.channel.closeChannel()
            logging.warning(
                "Canal RFCOMM ainda indisponível; tentativa=%d/3",
                channel_attempt,
            )
            time.sleep(channel_attempt * 2)
        else:
            raise RuntimeError("O canal RFCOMM 1 não abriu após 3 tentativas")

        self.mtu = int(self.channel.getMTU())
        logging.info("RFCOMM conectado; MTU=%d", self.mtu)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if self.channel is not None and self.channel.isOpen():
            self.channel.closeChannel()
        if self.device is not None and self.device.isConnected():
            self.device.closeConnection()
        logging.info("RFCOMM desconectado")

    def send(self, data: bytes) -> None:
        packet_size = min(self.mtu, RFCOMM_PACKET_SIZE)
        for offset in range(0, len(data), packet_size):
            packet = data[offset : offset + packet_size]
            transient_failures = 0
            while True:
                result = self.channel.writeSync_length_(packet, len(packet))
                result_code = result & 0xFFFFFFFF
                if result == 0:
                    break
                if result_code in TRANSIENT_WRITE_ERRORS and transient_failures < 60:
                    transient_failures += 1
                    logging.warning(
                        "Escrita pausada: erro=0x%08x, pacote=%d, tentativa=%d",
                        result_code,
                        len(packet),
                        transient_failures,
                    )
                    time.sleep(min(0.25 * transient_failures, 2))
                    continue
                raise RuntimeError(f"Falha de escrita: 0x{result_code:08x}")
            if PACKET_DELAY:
                time.sleep(PACKET_DELAY)


def configure_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=LOG_PATH,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )


def handle_job(client: socket.socket, address) -> None:
    logging.info("Trabalho recebido de %s:%s", *address)
    payload = bytearray()
    with client:
        while True:
            data = client.recv(8192)
            if not data:
                break
            payload.extend(data)

    LAST_JOB_PATH.write_bytes(payload)
    logging.info("Trabalho recebido por completo; bytes=%d", len(payload))
    with PeriPageConnection(ADDRESS) as printer:
        send_cups_job(printer, bytes(payload))
    logging.info("Trabalho concluído; bytes=%d", len(payload))


def send_cups_job(printer: PeriPageConnection, payload: bytes) -> None:
    darkness_commands = payload.count(DARKNESS_HIGH)
    if darkness_commands:
        payload = payload.replace(DARKNESS_HIGH, DARKNESS_MEDIUM)
        logging.info(
            "Intensidade térmica reduzida de alta para média; comandos=%d",
            darkness_commands,
        )

    cursor = 0
    raster_count = 0
    while cursor < len(payload):
        raster_start = payload.find(RASTER_PREFIX, cursor)
        if raster_start < 0:
            printer.send(payload[cursor:])
            break

        printer.send(payload[cursor:raster_start])
        if raster_start + 8 > len(payload):
            printer.send(payload[raster_start:])
            break

        command = payload[raster_start : raster_start + 4]
        row_bytes = int.from_bytes(payload[raster_start + 4 : raster_start + 6], "little")
        row_count = int.from_bytes(payload[raster_start + 6 : raster_start + 8], "little")
        raster_end = raster_start + 8 + row_bytes * row_count
        if row_bytes <= 0 or row_count <= 0 or raster_end > len(payload):
            logging.warning(
                "Cabeçalho raster inválido em %d: largura=%d, linhas=%d",
                raster_start,
                row_bytes,
                row_count,
            )
            printer.send(payload[raster_start:])
            break

        raster_count += 1
        logging.info(
            "Raster %d: largura=%d bytes, linhas=%d",
            raster_count,
            row_bytes,
            row_count,
        )
        image_data = payload[raster_start + 8 : raster_end]
        if row_count <= 1000:
            image_data += bytes(row_bytes * TRAILING_BLANK_ROWS)
            row_count += TRAILING_BLANK_ROWS
            logging.info(
                "Avanço final acrescentado: %d linhas brancas",
                TRAILING_BLANK_ROWS,
            )
        total_chunks = (row_count + RASTER_CHUNK_ROWS - 1) // RASTER_CHUNK_ROWS
        for chunk_index, first_row in enumerate(
            range(0, row_count, RASTER_CHUNK_ROWS), start=1
        ):
            chunk_height = min(RASTER_CHUNK_ROWS, row_count - first_row)
            chunk_start = first_row * row_bytes
            chunk_end = chunk_start + chunk_height * row_bytes
            chunk_data = image_data[chunk_start:chunk_end]
            header = (
                command
                + row_bytes.to_bytes(2, "little")
                + chunk_height.to_bytes(2, "little")
            )
            printer.send(RESET)
            printer.send(header)
            for offset in range(0, len(chunk_data), row_bytes):
                printer.send(chunk_data[offset : offset + row_bytes])
                if ROW_DELAY:
                    time.sleep(ROW_DELAY)
            if CHUNK_DELAY:
                time.sleep(CHUNK_DELAY)
            logging.info(
                "Raster %d: bloco %d/%d concluído; linhas=%d",
                raster_count,
                chunk_index,
                total_chunks,
                chunk_height,
            )
        cursor = raster_end

    logging.info("Rasters processados: %d", raster_count)


def main() -> int:
    configure_logging()
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(0))
    logging.info("Ponte iniciada em %s:%d", HOST, PORT)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(5)
        while True:
            client, address = server.accept()
            try:
                handle_job(client, address)
            except Exception:
                logging.exception("Falha no trabalho de impressão")
                client.close()


if __name__ == "__main__":
    sys.exit(main())
