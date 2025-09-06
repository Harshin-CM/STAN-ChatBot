from setuptools import setup, find_packages

setup(
    name="stan-chatbot",
    version="0.1.0",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        'flask==2.3.3',
        'flask-sqlalchemy==3.1.1',
        'python-dotenv==1.0.0',
        'flask-cors==4.0.0',
        'google-generativeai==0.3.0',
        'python-jose==3.3.0',
        'pydantic==2.5.2',
        'python-multipart==0.0.6',
        'pytest==7.4.2',
    ],
    extras_require={
        'dev': [
            'pytest-cov',
            'black',
            'flake8',
            'isort',
        ],
    },
    entry_points={
        'console_scripts': [
            'stan-chatbot=app:main',
        ],
    },
    author="STAN Internship Program",
    author_email="s.roy@getstan.app",
    description="A human-like conversational chatbot for the STAN Internship Challenge",
    long_description=open('README.md').read(),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/stan-chatbot",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires='>=3.8',
)
