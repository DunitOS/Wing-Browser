# Genuine WPE message source generation and native metadata

An isolated generation profile from upstream WPE WebKit 2.54.5
Source/WebKit/CMakeLists.txt (189 message inputs) and PlatformWPE.cmake
(3 inputs for unconditional WPE plus ENABLE_WPE_PLATFORM).
The declared profile has modern WPE platform enabled, media stream
and legacy WPE API disabled. This is not a successful full CMake
configuration and does not claim the complete target feature set.

Run generate-messages.py with the upstream WebKit source directory and
an empty output directory. It invokes the unchanged upstream Python
generator with the exact selected CMake input list. Two independent
runs generated 390 byte-identical actual files. The generated
MessageNames.cpp and header compiled against native Dunit WTF/C++ and
the existing JSC probe configuration. The witness checks ordinary
UI metadata: background color, page progress, document-load completion.
The compiled table contains 3,357 entries under the existing probe
configuration; three named entries were checked, not all entries.
No IPC dispatch, decoder, message sending, process authority or network
operation was tested. QEMU 256 MiB, NIC disabled: exit 0, clean VFS.

The existing verified kernel 734d401529847a450d260bd95e20eb71a627680f
was used because newer temporary builds were not available after the
workspace resumed; exact release ELF SHA is in proof.json.
The full serializer prerequisites remain incomplete:
HTTPHeaderNames.serialization.in must be genuinely generated and
SharedPreferencesForWebProcess.serialization.in requires the actual
Ruby GeneratePreferences.rb pipeline. Host Ruby is absent here.
No generated substitute, omitted dependency or full engine claim.

Place directory in established native workspace beside webkit-native-work.
Run generate-messages.py and build-message-names.sh, then ordinary local
terminal QEMU fixture using markers.json. See proof.json.
