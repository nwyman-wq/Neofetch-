from setuptools import setup

setup(
    name="neofetch-py",
    version="1.0.0",
    py_modules=["neo"],
    install_requires=[
        "psutil",
        "requests",
        "colorama",
        "distro"
    ],
    entry_points={
        "console_scripts": [
            "fetch=neo:main"
        ]
    }
)
