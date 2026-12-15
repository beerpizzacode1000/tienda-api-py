# Caso práctico: rescate de un repositorio con deuda técnica (Sesión 3)

Diagnostique el estado del módulo `pagos` con las herramientas del pipeline:

```bash
pip-audit -r requirements.txt          # dependencias vulnerables
bandit -r pagos -f txt                 # SAST: patrones inseguros
ruff check pagos --select C90,S,E,F    # complejidad y errores
gitleaks detect --no-git --source .    # secretos
pytest --cov=pagos --cov-branch        # pruebas y cobertura
```

Luego priorice con la matriz impacto/esfuerzo, corrija al menos dos hallazgos y
entregue el informe de una página (plantilla en docs/plantilla_informe_calidad.md).
