targetScope = 'resourceGroup'

@allowed(['dev', 'test'])
param environmentName string
@minLength(3)
@maxLength(24)
param workloadName string
@minLength(1)
@maxLength(20)
param releaseId string
@minLength(3)
@maxLength(64)
param ownerReference string
param location string = resourceGroup().location
@minLength(1)
param environmentResourceName string
@minLength(1)
param runtimeIdentityName string
@minLength(1)
param registryName string
@minLength(1)
param keyVaultName string
@minLength(1)
param evidenceStorageName string
@minLength(1)
param runtimeDatabaseSecretName string = 'nawa-runtime-database-url'
@minLength(1)
param migrationDatabaseSecretName string = 'nawa-migration-database-url'
@minLength(1)
param oidcSecretName string = 'nawa-oidc-client-secret'
@minLength(32)
@maxLength(32)
param runtimeDatabaseSecretVersion string
@minLength(32)
@maxLength(32)
param migrationDatabaseSecretVersion string
@minLength(32)
@maxLength(32)
param oidcSecretVersion string
@minLength(74)
param apiImage string
@minLength(74)
param webImage string
@minLength(74)
param workerImage string
@minLength(8)
param webOrigin string
@minLength(8)
param oidcIssuer string
@minLength(1)
param oidcClientId string

@description('False by default. Creating a manual migration job does not execute it or authorize later app creation.')
param enableApplication bool = false

var tags = {
  project: 'SecureCloudAI'
  workload: 'NAWA'
  environment: environmentName
  ownerReference: ownerReference
  managedBy: 'Bicep'
  purpose: 'synthetic-reference'
}
// Bind the reviewed source output to the same versioned deployment contract.
var nawaSourceRevision = loadJsonContent('../../../../workloads/nawa/contract.json', '$.source.revision')

module access './access.bicep' = {
  name: 'nawa-access-${environmentName}'
  params: {
    location: location
    tags: tags
    workloadName: workloadName
    runtimeIdentityName: runtimeIdentityName
    registryName: registryName
    keyVaultName: keyVaultName
    runtimeDatabaseSecretName: runtimeDatabaseSecretName
    migrationDatabaseSecretName: migrationDatabaseSecretName
    oidcSecretName: oidcSecretName
  }
}

module runtime './runtime.bicep' = {
  name: 'nawa-runtime-${environmentName}'
  params: {
    location: location
    tags: tags
    workloadName: workloadName
    environmentResourceName: environmentResourceName
    releaseId: releaseId
    evidenceStorageName: evidenceStorageName
    runtimeIdentityId: access.outputs.runtimeIdentityId
    migrationIdentityId: access.outputs.migrationIdentityId
    registryLoginServer: access.outputs.registryLoginServer
    keyVaultUri: access.outputs.keyVaultUri
    runtimeDatabaseSecretName: runtimeDatabaseSecretName
    runtimeDatabaseSecretVersion: runtimeDatabaseSecretVersion
    migrationDatabaseSecretName: migrationDatabaseSecretName
    migrationDatabaseSecretVersion: migrationDatabaseSecretVersion
    oidcSecretName: oidcSecretName
    oidcSecretVersion: oidcSecretVersion
    apiImage: apiImage
    webImage: webImage
    workerImage: workerImage
    webOrigin: webOrigin
    oidcIssuer: oidcIssuer
    oidcClientId: oidcClientId
    enableApplication: enableApplication
  }
}

output migrationJobId string = runtime.outputs.migrationJobId
output applicationCreationEnabled bool = runtime.outputs.applicationCreationEnabled
output sourceRevision string = nawaSourceRevision
output deploymentApproved bool = false
