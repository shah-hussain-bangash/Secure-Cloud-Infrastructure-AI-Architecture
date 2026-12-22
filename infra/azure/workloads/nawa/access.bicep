param location string
param tags object
param workloadName string
param runtimeIdentityName string
param registryName string
param keyVaultName string
param runtimeDatabaseSecretName string
param migrationDatabaseSecretName string
param oidcSecretName string

resource runtimeIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = {
  name: runtimeIdentityName
}
resource registry 'Microsoft.ContainerRegistry/registries@2026-11-01' existing = {
  name: registryName
}
resource vault 'Microsoft.KeyVault/vaults@2024-11-01' existing = {
  name: keyVaultName
}
resource runtimeDbSecret 'Microsoft.KeyVault/vaults/secrets@2024-11-01' existing = {
  parent: vault
  name: runtimeDatabaseSecretName
}
resource migrationDbSecret 'Microsoft.KeyVault/vaults/secrets@2024-11-01' existing = {
  parent: vault
  name: migrationDatabaseSecretName
}
resource oidcSecret 'Microsoft.KeyVault/vaults/secrets@2024-11-01' existing = {
  parent: vault
  name: oidcSecretName
}

resource migrationIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: '${workloadName}-migration'
  location: location
  tags: tags
}

var secretsUserRole = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')
var acrPullRole = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')

resource runtimeDbReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(runtimeDbSecret.id, runtimeIdentity.id, secretsUserRole)
  scope: runtimeDbSecret
  properties: {
    principalId: runtimeIdentity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: secretsUserRole
  }
}
resource runtimeOidcReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(oidcSecret.id, runtimeIdentity.id, secretsUserRole)
  scope: oidcSecret
  properties: {
    principalId: runtimeIdentity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: secretsUserRole
  }
}
resource migrationDbReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(migrationDbSecret.id, migrationIdentity.id, secretsUserRole)
  scope: migrationDbSecret
  properties: {
    principalId: migrationIdentity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: secretsUserRole
  }
}
resource migrationRegistryPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, migrationIdentity.id, acrPullRole)
  scope: registry
  properties: {
    principalId: migrationIdentity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: acrPullRole
  }
}

output runtimeIdentityId string = runtimeIdentity.id
output migrationIdentityId string = migrationIdentity.id
output registryLoginServer string = registry.properties.loginServer
output keyVaultUri string = vault.properties.vaultUri
