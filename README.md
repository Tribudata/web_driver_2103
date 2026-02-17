Robot de Descarga Automática DIAN/MUISCA

Este proyecto automatiza la descarga de formatos y reportes desde la plataforma MUISCA de la DIAN utilizando Selenium y Python.

📋 Requisitos Previos

Tener Google Chrome instalado.

Tener Python 3.8 o superior.

🚀 Instalación

Clonar el repositorio:

git clone <url-de-tu-repo>
cd <nombre-de-la-carpeta>


Crear un entorno virtual (recomendado):

python -m venv venv
# En Windows:
venv\Scripts\activate


Instalar dependencias:

pip install -r requirements.txt


⚙️ Configuración del Navegador (Modo Debug)

Para evitar captchas y logins repetitivos, el robot reutiliza tu sesión de Chrome:

Cierra todas las ventanas de Chrome.

Ejecuta el archivo HABILITAR_DEBUG_CHROME_ABIERTO.bat.

Inicia sesión en la DIAN manualmente en la ventana que se abre.

Ejecuta el robot.

▶️ Ejecución

python main.py


📂 Salida de Archivos

El robot organizará todo automáticamente en:

/temp_downloads: Descargas temporales.

/Documentos_Organizados: Archivos finales renombrados por radicado."# web_driver_2103" 
