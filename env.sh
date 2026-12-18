# shared settings for every runner in this comparison
export ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
export UDID=1E273101-2926-4A76-88D0-544C7EA5C2FD          # iPhone 17, iOS 26.5
export BUNDLE=com.example.IceCubesApp
export APP_PATH="$ROOT/build/DerivedData/Build/Products/Debug-iphonesimulator/Ice Cubes.app"
export ARGENT_HOME_DIR="$ROOT/.argent-home"               # private Argent 0.39 tool-server
