#!/usr/bin/env python3
"""Move the red target of the colour world around a circle.

The script calls the world's set_pose service (provided by Gazebo's
UserCommands system) through the gz command-line tool, so it needs no
ROS interface. Stop it with Ctrl+C.

  ros2 run course_bringup move_target.py
  ros2 run course_bringup move_target.py --radius 1.2 --period 60
"""

import argparse
import math
import shutil
import subprocess
import sys
import time


def target_position(t, radius, period):
    """Point on a circle of the given radius, one lap every period seconds."""
    phase = 2.0 * math.pi * t / period
    return radius * math.cos(phase), radius * math.sin(phase)


def set_pose(world, model, x, y, z):
    request = (f'name: "{model}", '
               f'position: {{x: {x:.3f}, y: {y:.3f}, z: {z:.3f}}}')
    cmd = ['gz', 'service', '-s', f'/world/{world}/set_pose',
           '--reqtype', 'gz.msgs.Pose', '--reptype', 'gz.msgs.Boolean',
           '--timeout', '1000', '--req', request]
    return subprocess.run(cmd, capture_output=True, text=True).returncode == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--world', default='colour_targets')
    parser.add_argument('--model', default='red_target')
    parser.add_argument('--radius', type=float, default=1.5)
    parser.add_argument('--period', type=float, default=40.0,
                        help='seconds per lap')
    parser.add_argument('--rate', type=float, default=2.0,
                        help='pose updates per second')
    args, _ = parser.parse_known_args()

    if shutil.which('gz') is None:
        sys.exit('gz not found: source /opt/ros/jazzy/setup.bash first')

    print(f'Moving {args.model} on a {args.radius} m circle, '
          f'{args.period} s per lap. Ctrl+C to stop.')
    start = time.monotonic()
    try:
        while True:
            x, y = target_position(time.monotonic() - start,
                                   args.radius, args.period)
            if not set_pose(args.world, args.model, x, y, 0.15):
                print('set_pose failed: is the colour world running?')
            time.sleep(1.0 / args.rate)
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
