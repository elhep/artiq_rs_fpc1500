from setuptools import find_packages, setup

with open("requirements.txt") as f:
    required = f.read().splitlines()

setup(
    name="artiq_rs_fpc1500",
    install_requires=required,
    packages=find_packages(),
    entry_points={
        "console_scripts": [
            "aqctl_artiq_rs_fpc1500 = artiq_rs_fpc1500.aqctl_artiq_rs_fpc1500:main",
        ],
    },
)
