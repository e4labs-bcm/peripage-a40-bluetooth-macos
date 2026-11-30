#!/bin/zsh

set -euo pipefail

project_dir="${0:A:h}"
source_dir="$project_dir/source"
build_dir="$project_dir/build"
stage_dir="$build_dir/stage"
resources_dir="$build_dir/resources"
app_dir="$stage_dir/Applications/PeriPage Bluetooth Bridge.app"
contents_dir="$app_dir/Contents"
site_packages_src="${PERIPAGE_SITE_PACKAGES:-$HOME/.peripage-venv/lib/python3.9/site-packages}"
site_packages_dst="$contents_dir/Resources/site-packages"
python_src="/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework"
python_dst="$contents_dir/Frameworks/Python3.framework"
component_pkg="$build_dir/PeriPageBluetooth-component.pkg"
output_pkg="$project_dir/PeriPage-A40-Bluetooth-Installer.pkg"

rm -rf "$stage_dir" "$resources_dir" "$component_pkg" "$output_pkg"
mkdir -p \
    "$contents_dir/MacOS" \
    "$contents_dir/Resources" \
    "$site_packages_dst" \
    "$contents_dir/Frameworks" \
    "$stage_dir/Library/LaunchAgents" \
    "$stage_dir/Library/Printers/PeriPage/Filter" \
    "$stage_dir/Library/Printers/PPDs/Contents/Resources" \
    "$stage_dir/Library/Application Support/PeriPage Bluetooth" \
    "$resources_dir"

ditto "$python_src" "$python_dst"

for item in \
    objc Foundation IOBluetooth CoreFoundation AppKit PyObjCTools Cocoa \
    pyobjc_core-10.3.2.dist-info \
    pyobjc_framework_Cocoa-10.3.2.dist-info \
    pyobjc_framework_IOBluetooth-10.3.2.dist-info
do
    ditto "$site_packages_src/$item" "$site_packages_dst/$item"
done

cp "$source_dir/Info.plist" "$contents_dir/Info.plist"
cp "$source_dir/PeriPageBluetoothBridge" "$contents_dir/MacOS/PeriPageBluetoothBridge"
cp "$source_dir/peripage_bridge.py" "$contents_dir/Resources/peripage_bridge.py"
cp "$source_dir/com.peripage.bluetooth-bridge.plist" "$stage_dir/Library/LaunchAgents/com.peripage.bluetooth-bridge.plist"
cp /Library/Printers/PeriPage/Filter/rastertolabel "$stage_dir/Library/Printers/PeriPage/Filter/rastertolabel"
cp /etc/cups/ppd/PeriPage_A4.ppd "$stage_dir/Library/Printers/PPDs/Contents/Resources/PeriPage_A40.ppd"
cp "$project_dir/README.md" "$stage_dir/Library/Application Support/PeriPage Bluetooth/README.md"
cp "$source_dir/welcome.html" "$resources_dir/welcome.html"
cp "$source_dir/conclusion.html" "$resources_dir/conclusion.html"

chmod 755 "$contents_dir/MacOS/PeriPageBluetoothBridge" "$stage_dir/Library/Printers/PeriPage/Filter/rastertolabel"
chmod 755 "$project_dir/scripts/postinstall"
plutil -lint "$contents_dir/Info.plist" "$stage_dir/Library/LaunchAgents/com.peripage.bluetooth-bridge.plist"
codesign --force --deep --sign - "$app_dir"

pkgbuild \
    --root "$stage_dir" \
    --scripts "$project_dir/scripts" \
    --identifier com.peripage.bluetooth.pkg \
    --version 1.0.0 \
    --install-location / \
    "$component_pkg"

productbuild \
    --distribution "$source_dir/Distribution.xml" \
    --resources "$resources_dir" \
    --package-path "$build_dir" \
    "$output_pkg"

echo "$output_pkg"
