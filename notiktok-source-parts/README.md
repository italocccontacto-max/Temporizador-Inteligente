# NoTikTok Installer Block 2.3.8 — GitHub Actions build

This is an isolated CI branch, based on the existing NoTikTok feature branch. It does not alter the default branch or the Timer/IRROVICAS projects.

The build workflow reconstructs the source archive from six text fragments and verifies its SHA-256 before extraction:
`4253f0d75770abf6180f7617730c879d1ec27b3c2e839c8e4d977da7d4b6d300`.

It runs both host regression scripts and builds debug and release APK variants with JDK 17, Gradle 8.7, Android SDK 35 and Build Tools 35.0.0. It validates package id/version, resources.arsc compression/alignment, ZIP CRCs, zipalign and debug signing.

The debug artifact uses the ephemeral GitHub runner debug key and is not presumed compatible with an existing installation. The release is unsigned unless the repository Actions secrets contain the original signing keystore and password material. When configured, the workflow compares the resulting certificate SHA-256 against the supplied expected digest and fails on mismatch.

No private key or password is stored in this branch.
