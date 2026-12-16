# Pulse Check · Python

Auditoría estadística de una serie de sensores sin paquetes externos. Desde esta carpeta:

```sh
python pulse.py ./sample.json --interval 300 --window 9
python -m unittest
```

Para cada variable compara la lectura con la mediana de las nueve anteriores. Reporta una desviación si la distancia supera el mayor entre cuatro veces la MAD escalada por 1.4826 y un mínimo absoluto (0.25 pH, 0.2 mS/cm o 1.5 °C). El mínimo evita alertas por ruido cuando la mediana de las desviaciones absolutas es cero.

Un intervalo mayor a 1.5 veces el esperado reinicia las ventanas. No hay detección de desviaciones durante el calentamiento. Una deriva gradual puede pasar inadvertida. La entrada debe estar [ordenada](#datos); el programa falla ante tiempos duplicados. La salida JSON incluye el total y la lista de eventos.
## Datos

[sample.json](sample.json) contiene datos **simulados**, no mediciones de Hidroponia Pro. Una estación por archivo, cada cinco minutos. Cada objeto incluye:

- time: segundos Unix UTC enteros no negativos, sin repetir y en orden para el análisis.
- ph: número entre 0 y 14.
- ec: conductividad en mS/cm, no negativa.
- temp: temperatura del agua en °C.

Los umbrales son ilustrativos: no son instrucciones para controlar equipos ni diagnosticar cultivos.


## Licencia

[MIT](LICENSE)

## Automatización

`python pulse.py sample.json --fail-on-events` imprime el mismo informe JSON y devuelve código 1 si detecta eventos, 0 si no hay eventos y 2 si los argumentos o datos son inválidos. Sin la opción, un informe válido devuelve 0. Las desviaciones incluyen `baseline` (mediana) y `threshold` (distancia límite en las unidades de la variable, redondeada a seis decimales).
