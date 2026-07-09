# PowerShell script to generate gRPC code from thinkwell.proto
# Requires protobuf compiler (protoc) and the grpc_csharp_plugin in PATH.
$protoPath = Join-Path $PSScriptRoot "..\ai_assistant\ui_bridge\thinkwell.proto"

# Output directories for generated files
$csOut = Join-Path $PSScriptRoot "..\winui_frontend\ThinkWell.WinUI\Generated"
if (-not (Test-Path $csOut)) { New-Item -ItemType Directory -Path $csOut | Out-Null }

Write-Host "Generating C# gRPC client..."
protoc --csharp_out=$csOut --grpc_out=$csOut --plugin=protoc-gen-grpc=`"grpc_csharp_plugin`" -I $(Split-Path $protoPath) $protoPath

Write-Host "Generating Python stubs..."
python -m grpc_tools.protoc -I $(Split-Path $protoPath) --python_out=$(Split-Path $protoPath) --grpc_python_out=$(Split-Path $protoPath) $protoPath

Write-Host "Done."
