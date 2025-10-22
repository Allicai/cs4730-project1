#!/usr/bin/env python3
import ipaddress
import socket
import select
import time
import argparse
import sys

HELLO_MSG = b"HELLO"
ACK_MSG = b"ACK"
SELECT_TIMEOUT = 0.5  # seconds


def main():
    parser = argparse.ArgumentParser(
        description="UDP HELLO/ACK peer discovery starter code."
    )
    parser.add_argument(
        "--peers", nargs="+", required=True,
        help="List of peer hostnames or IP addresses to contact."
    )
    parser.add_argument(
        "--port", type=int, default=50000,
        help="UDP port number to use (default: 50000)."
    )
    parser.add_argument(
        "--timeout", type=float, default=5.0,
        help="Total timeout in seconds before exiting (default: 5.0)."
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Enable detailed debug output."
    )
    args = parser.parse_args()

    run_peer(args)


def run_peer(args):
    # start peer from command line arguments
    #
    # peer sends a HELLO message to all specified peers, then
    # waits for either a HELLO message from each peer or times out

    # function that logs if verbose is enabled - helps ensure no extra prints in non-verbose mode according to the instructions
    def log(msg):
        if args.verbose:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("", args.port))

    my_ip = get_my_ip()
    log(f"My IP: {my_ip}")
    log(f"Listening on UDP port {args.port}")
    peer_ips = {}
    for peer in args.peers:
        try:
            ip = socket.gethostbyname(peer)
            peer_ips[peer] = ip
        except socket.gaierror as e:
            print(f"Could not resolve {peer}: {e}", file=sys.stderr)

    log(f"Peers resolved: {peer_ips}")

    expected_peers = set(peer_ips.values()) - {my_ip}

    # using sets so we can easily track who we've heard from
    sent_hellos = set()
    received_hellos = set()
    received_acks = {}  # ip -> domain mapping

    start_time = time.time()

    # Send HELLO once to all peers and skip self
    for peer, ip in peer_ips.items():
        if ip == my_ip:
            continue
        sock.sendto(HELLO_MSG, (ip, args.port))
        sent_hellos.add(ip)
        log(f"Sent HELLO to {peer} ({ip})")

    while True:
        now = time.time()
        if now - start_time > args.timeout:
            log("Timeout reached.")
            break  # timeout reached, still print DONE

        readable, _, _ = select.select([sock], [], [], SELECT_TIMEOUT)
        if not readable:
            # Check completion
            if received_hellos == expected_peers and set(received_acks.keys()) == expected_peers:
                log("Protocol complete, all peers responded.")
                break
            continue

        data, addr = sock.recvfrom(65535)
        msg = data.strip()
        sender_ip = addr[0]
        sender_domain = get_domain_name(sender_ip)

        # Skip self
        if sender_ip == my_ip:
            continue

        if msg == HELLO_MSG:
            received_hellos.add(sender_ip)
            log(f"Received HELLO from {sender_domain} ({sender_ip})")
            if sender_ip not in received_acks:  # ACK wasn't sent yet
                sock.sendto(ACK_MSG, (sender_ip, args.port))
                received_acks[sender_ip] = sender_domain
                log(f"Sent ACK to {sender_domain} ({sender_ip})")
        elif msg == ACK_MSG:
            received_acks[sender_ip] = sender_domain
            log(f"Received ACK from {sender_domain} ({sender_ip})")

    # Determine if lowest IP
    all_ips = sorted(list(expected_peers | {my_ip}), key=ipaddress.ip_address)
    if my_ip == all_ips[0]:
        ack_list = sorted([(domain, ip) for ip, domain in received_acks.items()],
                          key=lambda x: ipaddress.ip_address(x[1]))
        formatted = ', '.join(f'({d}, {ip})' for d, ip in ack_list)
        print(f'DONE: {formatted}')
    else:
        print("DONE")

    sock.close()


def get_my_ip():
    """Get local IP address."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()


def get_domain_name(ip):
    """Resolve IP to domain, fallback to IP."""
    try:
        return socket.gethostbyaddr(ip)[0]
    except socket.herror:
        return ip


if __name__ == "__main__":
    main()
