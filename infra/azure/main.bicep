targetScope = 'resourceGroup'

@description('Compile/review profiles only; production is deliberately excluded.')
@allowed(['dev', 'test'])
param environmentName string

@description('Region requires availability, residency and quota review before any deployment.')
param location string = resourceGroup().location

@description('Approved ownership reference required before deployment; examples are placeholders.')
@minLength(3)
@maxLength(64)
param ownerReference string

@allowed([30, 60, 90])
param logRetentionDays int = 30

@minValue(1)
@maxValue(5)
param logDailyQuotaGb int = 1

var suffix = uniqueString(resourceGroup().id, environmentName)
var stem = 'scai-${environmentName}-${suffix}'
var tags = {
  project: 'SecureCloudAI'
  environment: environmentName
  ownerReference: ownerReference
  managedBy: 'Bicep'
  purpose: 'synthetic-reference'
}

module registryIdentity './modules/registry-identity.bicep' = {
  name: 'registry-identity-${environmentName}'
  params: {
    registryName: 'scai${environmentName}${suffix}'
    identityName: '${stem}-runtime'
    location: location
    tags: tags
  }
}

module hosting './modules/hosting-observability.bicep' = {
  name: 'hosting-observability-${environmentName}'
  params: {
    environmentResourceName: '${stem}-env'
    workspaceName: '${stem}-logs'
    location: location
    tags: tags
    retentionDays: logRetentionDays
    dailyQuotaGb: logDailyQuotaGb
  }
}

output registryId string = registryIdentity.outputs.registryId
output registryLoginServer string = registryIdentity.outputs.registryLoginServer
output runtimeIdentityId string = registryIdentity.outputs.runtimeIdentityId
output environmentId string = hosting.outputs.environmentId
output workspaceId string = hosting.outputs.workspaceId
output workloadDeploymentIncluded bool = false
