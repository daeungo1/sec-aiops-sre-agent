// GitHub Actions signs in without a stored password (OIDC). One identity for each job, each with only the access that job needs.
// Both are managed identities in this resource group, so deleting the group removes them.
targetScope = 'resourceGroup'

param location string = resourceGroup().location
param agentName string = 'sre-aiops-demo'
// New repositories put IDs in the OIDC subject: owner@ownerId/name@repositoryId. Older ones use owner/name.
// gh api repos/OWNER/NAME --jq '"\(.owner.login)@\(.owner.id)/\(.name)@\(.id)"' prints the new form. The azure/login step prints the real "subject claim".
@description('Repository part of the OIDC subject.')
param repository string
@description('Also create the identity that can upgrade MySQL servers in this resource group.')
param allowMySqlUpgrade bool = true

var tags = { purpose: 'aiops-sre-agent-test' }
var issuer = 'https://token.actions.githubusercontent.com'
var sreAgentStandardUser = '2d84a65a-63b2-4343-bbb6-31105d857bc1'

resource agent 'Microsoft.App/agents@2025-05-01-preview' existing = { name: agentName }

// ---- pr-review.yml: may only talk to the agent ----
resource review 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-github-pr-review'
  location: location
  tags: tags
  resource pullRequest 'federatedIdentityCredentials' = {
    name: 'pull-request'
    properties: { issuer: issuer, subject: 'repo:${repository}:pull_request', audiences: [ 'api://AzureADTokenExchange' ] }
  }
}

resource reviewAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(agent.id, review.id, sreAgentStandardUser)
  scope: agent
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', sreAgentStandardUser)
    principalId: review.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// ---- mysql-upgrade.yml: MySQL servers only, and only from the two GitHub environments ----
resource upgrade 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = if (allowMySqlUpgrade) {
  name: 'id-github-mysql-upgrade'
  location: location
  tags: tags
}

@batchSize(1) // Azure refuses parallel writes of federated credentials.
resource upgradeEnvironments 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31' = [for environment in [ 'rehearsal', 'production' ]: if (allowMySqlUpgrade) {
  parent: upgrade
  name: 'environment-${environment}'
  properties: { issuer: issuer, subject: 'repo:${repository}:environment:${environment}', audiences: [ 'api://AzureADTokenExchange' ] }
}]

resource mysqlOperator 'Microsoft.Authorization/roleDefinitions@2022-04-01' = if (allowMySqlUpgrade) {
  name: guid(resourceGroup().id, 'mysql-upgrade-operator')
  properties: {
    roleName: 'MySQL upgrade operator (${resourceGroup().name})'
    description: 'Restore, back up, scale and upgrade MySQL flexible servers in one resource group.'
    type: 'CustomRole'
    assignableScopes: [ resourceGroup().id ]
    permissions: [
      {
        actions: [
          'Microsoft.DBforMySQL/flexibleServers/*'
          'Microsoft.DBforMySQL/locations/*'
          'Microsoft.DBforMySQL/checkNameAvailability/action'
          'Microsoft.Resources/subscriptions/resourceGroups/read'
        ]
        // The upgrade never needs these. Deleting a server stays allowed, because the rehearsal removes its own copy:
        // both environments therefore need a reviewer. For real use, give the rehearsal its own identity and resource group.
        notActions: [
          'Microsoft.DBforMySQL/flexibleServers/administrators/write'
          'Microsoft.DBforMySQL/flexibleServers/administrators/delete'
          'Microsoft.DBforMySQL/flexibleServers/firewallRules/write'
          'Microsoft.DBforMySQL/flexibleServers/firewallRules/delete'
          'Microsoft.DBforMySQL/flexibleServers/databases/write'
          'Microsoft.DBforMySQL/flexibleServers/databases/delete'
          'Microsoft.DBforMySQL/flexibleServers/privateEndpointConnections/write'
          'Microsoft.DBforMySQL/flexibleServers/privateEndpointConnections/delete'
          'Microsoft.DBforMySQL/flexibleServers/privateEndpointConnectionsApproval/action'
          'Microsoft.DBforMySQL/flexibleServers/detachVNet/action'
        ]
      }
    ]
  }
}

resource upgradeAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (allowMySqlUpgrade) {
  name: guid(resourceGroup().id, 'id-github-mysql-upgrade')
  properties: {
    roleDefinitionId: mysqlOperator.id
    principalId: upgrade!.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

output reviewClientId string = review.properties.clientId
output upgradeClientId string = allowMySqlUpgrade ? upgrade!.properties.clientId : ''
