$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$account = az account show -o json | ConvertFrom-Json
if ($account.name -ne 'Azure subscription 1' -or $account.state -ne 'Enabled') { throw 'Vérifier votre abonnement actif' }
$env:ARM_SUBSCRIPTION_ID = $account.id
$env:TF_VAR_ssh_public_key = (Get-Content ./admin.pub -Raw).Trim()
$exists = az group exists -n rg-heart-demo -o tsv
if ($LASTEXITCODE -or $exists -ne 'false') { throw 'Groupe existant ou accès refusé. Vérifier le groupe et le state avant de continuer.' }
terraform init -input=false
if ($LASTEXITCODE) { throw 'terraform init' }
terraform validate
if ($LASTEXITCODE) { throw 'terraform validate' }
terraform plan -input=false '-out=demo.tfplan'
if ($LASTEXITCODE) { throw 'terraform plan' }
