undefined
## Publicación de betas (mantenimiento)

La tarea `publish-beta` de GitHub Actions solo se ejecuta con un push intencionado a `publish-beta/<versión>`, después de los cuatro trabajos de prueba. Comprueba que la rama, `manifest.json`, `package.json` y las notas del changelog coinciden. Publica una pre-release de GitHub apuntando al commit exacto verificado; nunca publica desde `main` o una pull request ni sobrescribe una Release existente. El permiso de escritura de contenidos se limita a esa tarea. Las versiones estables se publican de forma explícita tras una validación real de la instalación.
