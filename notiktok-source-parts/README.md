# NoTikTok Installer Block 2.3.8 — GitHub Actions build

This isolated CI branch does not modify the default branch or Timer/IRROVICAS projects.

The source tree is stored in four Base64 parts under this folder. The workflow concatenates them and verifies the resulting XZ archive SHA-256:
`28a611302132ea1c52ba1f6808bde640290bc015db81f6416e08c62c6ecd65ce`.

It runs source regression tests, then compiles debug and release APKs with JDK 17, Gradle 8.7, Android SDK 35 and Build Tools 35.0.0. It validates package ID/version, resources.arsc compression/alignment, ZIP CRCs, zipalign and Android APK signatures.

The debug APK uses the ephemeral GitHub runner debug key and is not presumed compatible with an existing installation. The release is unsigned unless the repository Actions secrets contain the original signing keystore. When configured, the workflow validates the release signer against the supplied expected certificate SHA-256 and fails on mismatch.

No signing key or password is stored in this branch.
