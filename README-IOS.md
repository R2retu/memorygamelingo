# Conversión a iOS — Memory Game Lingo

Estado: preparación lista. Falta la cuenta de desarrollador de Apple para
firmar y publicar; el build sin firma valida que el proyecto compila.

## 1. Estado del proyecto iOS (revisado 2026-12-03)

El build de Android ya generó el scaffold iOS en `build/flutter/ios`
(no se versiona: `build/` está en `.gitignore`; `flet build ipa` lo
regenera en el runner a partir de `pyproject.toml`).

| Elemento | Estado |
|---|---|
| Bundle ID | `com.r2retu.memorygamelingo` ✅ |
| Nombre visible | «El Rincón de Olga Lucia» ✅ |
| Ícono | Set completo (25 tamaños, 1024×1024 maestro) desde `assets/icon.png` ✅ |
| LaunchScreen / Main storyboard | Presentes ✅ |
| iOS mínimo | 13.0 (Podfile y `IPHONEOS_DEPLOYMENT_TARGET`) |
| Versión | 1.0.0 (build 1) |
| Firma | Nada configurado: sin Team ID, sin certificado, sin provisioning profile |
| `exportOptions.plist` | Método `debugging`, perfil vacío (lo regenera `flet build ipa`) |

No se tocó la lógica del juego ni los archivos de Android. No hizo falta
cambiar `main.py`, `requirements.txt` ni `pyproject.toml` para iOS.

## 2. Ruta elegida: GitHub Actions (runner macOS)

| | GitHub Actions | Codemagic |
|---|---|---|
| Costo para este repo (público) | **$0** — los runners estándar, incluido macOS, son gratuitos en repos públicos | $0 hasta 500 min M2/mes (plan personal, 1 usuario, 1 build a la vez); luego $0.095/min |
| Cuenta nueva | No (ya está GitHub) | Sí, cuenta en Codemagic + `codemagic.yaml` |
| Firma gestionada | No; hay que pasar certificados como secrets | Sí, gestiona certificados y App Store Connect |
| Dónde vive la config | `.github/workflows/build-ios.yml` en el repo | `codemagic.yaml` en el repo |

**Decisión:** GitHub Actions. El repo ya es público (costo $0), no pide
otra cuenta y el workflow queda versionado. Codemagic queda como plan B
si más adelante se prefiere su firma gestionada o su interfaz visual.

## 3. Qué hace el workflow (`.github/workflows/build-ios.yml`)

- Disparo manual (`workflow_dispatch`) — no corre solo en cada push.
- Runner `macos-15`, Python 3.13, Flutter 3.38.7, Xcode 16.4 si está
  instalado, Flet 0.80.5.
- `flet build ipa --yes`: sin provisioning profile configurado, Flet
  pasa `--no-codesign` automáticamente (flet-cli 0.80.5).
- Sube el IPA como artefacto (retención 7 días).

**El IPA sin firmar NO se puede instalar en un iPhone real.** Solo
valida que todo compila. Para instalar en un iPhone o subir a
TestFlight/App Store hace falta firmar (sección 4).

### Cómo probarlo

1. Subir el workflow a GitHub (rama master).
2. En GitHub: **Actions → "Build iOS (unsigned IPA)" → Run workflow**.
3. Al terminar, descargar el artefacto `memorygamelingo-unsigned-ipa`.
4. Si falla, revisar el log del paso que falló; lo más probable es la
   versión de Xcode o de Flutter en el runner.

## 4. Qué falta de Arturo, en orden, para el IPA firmado y App Store

Nada de esto se puede hacer sin él; no crear cuentas ni gastar dinero
sin su aprobación expresa en cada paso.

1. **Cuenta de Apple ID** (la suya, o la de Olga si la app será de
   ella): la que será dueña de la app en App Store.
2. **Inscribirse en el Apple Developer Program: $99/año**
   (developer.apple.com → Enroll). Sin esto NO se puede publicar en
   App Store ni usar TestFlight. Un Apple ID gratis solo firma para
   probar en sus propios dispositivos (7 días).
3. **Team ID** (10 caracteres, en developer.apple.com → Membership).
4. **Registrar el App ID** con el Bundle ID
   `com.r2retu.memorygamelingo` en el portal de desarrollador.
5. **Certificado de distribución** (archivo .p12 + contraseña).
6. **Provisioning profile de distribución (App Store)** para ese
   Bundle ID.
7. **App Store Connect API key** (archivo .p8, Key ID e Issuer ID)
   para subir el build desde CI, o subirlo a mano desde Xcode.
8. Guardar todo lo anterior como **GitHub Secrets** del repo
   (`P12_BASE64`, `P12_PASSWORD`, `PROVISIONING_PROFILE_BASE64`,
   `KEYCHAIN_PASSWORD`, `APP_STORE_CONNECT_API_KEY`, etc.) y añadir
   al workflow el paso de firma + `--ios-team-id`,
   `--ios-provisioning-profile`, `--ios-signing-certificate` y
   `--ios-export-method app-store-connect`.
9. Para la ficha de App Store (al final): descripción, capturas de
   pantalla, ícono, categoría, política de privacidad y respuestas
   de exportación (el juego no usa cifrado no exento).

## 5. Siguiente paso recomendado

1. Arturo: probar el APK en la tableta Fire 7 (pendiente de esta noche).
2. Subir el workflow a GitHub y correrlo una vez para validar que el
   IPA sin firmar compila en la nube (costo $0).
3. Cuando él decida, crear la cuenta de desarrollador de Apple
   ($99/año) y preparar la firma con los pasos de la sección 4.
