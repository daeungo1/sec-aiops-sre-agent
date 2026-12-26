param principalId string
param groupRoles array
param aksName string
param aksRoles array

resource aks 'Microsoft.ContainerService/managedClusters@2024-09-01' existing = { name: aksName }

resource onGroup 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for role in groupRoles: {
  name: guid(resourceGroup().id, principalId, role)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role)
    principalId: principalId
    principalType: 'ServicePrincipal'
  }
}]

resource onCluster 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for role in aksRoles: {
  name: guid(aks.id, principalId, role)
  scope: aks
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role)
    principalId: principalId
    principalType: 'ServicePrincipal'
  }
}]
