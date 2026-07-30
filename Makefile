PYTHON ?= python3
VENV := .venv
VENV_PY := $(VENV)/bin/python
VENV_PIP := $(VENV)/bin/pip
KERNEL_NAME := option-trading

.PHONY: setup venv install kernel notebook lab clean

setup: venv install kernel
	@echo "Listo. Abre los notebooks en notebooks/ y selecciona el kernel '$(KERNEL_NAME)'."

venv:
	@test -d $(VENV) || $(PYTHON) -m venv $(VENV)

install: venv
	$(VENV_PIP) install --upgrade pip
	$(VENV_PIP) install -r requirements.txt

kernel: install
	$(VENV_PY) -m ipykernel install --user --name=$(KERNEL_NAME) --display-name "Python (option-trading)"

notebook: install
	$(VENV_PY) -m jupyter notebook notebooks

lab: install
	$(VENV_PY) -m jupyter lab notebooks

clean:
	rm -rf $(VENV)
	jupyter kernelspec remove -f $(KERNEL_NAME) 2>/dev/null || true
