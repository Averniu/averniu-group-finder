# -*- coding: utf-8 -*-
from setuptools import setup

setup(
    name="averniu-group-finder",
    version="1.0.0",
    description="Multi-threaded Roblox group scanner with Discord webhook notifications",
    author="Averniu",
    py_modules=["averniu_group_finder"],
    install_requires=[],
    entry_points={
        "console_scripts": [
            "averniu-group-finder = averniu_group_finder:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 2.7",
        "Operating System :: Microsoft :: Windows",
    ],
)