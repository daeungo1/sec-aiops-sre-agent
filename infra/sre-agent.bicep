// One Azure SRE Agent for the six AIOps custom agents. Reads the monitored resource group. The only role with writes is
// Monitoring Contributor, which the agent needs to acknowledge alerts; tool policy and hooks block its other writes.
targetScope = 'resourceGroup'

param location string = resourceGroup().location
param agentName string = 'sre-aiops-demo'
param aksName string
param workspaceName string
@allowed([ 'Anthropic', 'MicrosoftFoundry' ])
@description('Check the inference location of each provider before using customer data.')
param modelProvider string = 'Anthropic'
@description('Monthly cap for active-flow AAU. Always-on usage is billed separately.')
param monthlyAgentUnitLimit int = 5000

var tags = { purpose: 'aiops-sre-agent-test' }
var roles = {
  reader: 'acdd72a7-3385-48ef-bd42-f606fba81ae7'
  logAnalyticsReader: '73c42c96-874c-492b-b04d-ab87d138a893'
  monitoringReader: '43d0d8ad-25c7-4714-9337-8ba259a9fe05'
}
// Cluster data plane: "RBAC Reader" can list workloads and logs but cannot read Secrets.
var aksRoles = {
  clusterUser: '4abbcc35-e782-43d8-92c5-2d3f1bd2253f'
  rbacReader: '7f6c6a51-bcf8-42ba-9220-52d62157d7db'
}
var monitoringContributor = '749f88d5-cbae-40b8-bcfc-e573ddc772fa'
var sreAgentAdministrator = 'e79298df-d852-4c6d-84f9-5d13249d1e55'

resource law 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = { name: workspaceName }
resource aks 'Microsoft.ContainerService/managedClusters@2024-09-01' existing = { name: aksName }

// Traces of the agent itself: model calls, tool calls and handoffs, used for token usage by agent.
resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'appi-${agentName}'
  location: location
  tags: tags
  kind: 'web'
  properties: { Application_Type: 'web', WorkspaceResourceId: law.id }
}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-${agentName}'
  location: location
  tags: tags
}

#disable-next-line BCP081
resource agent 'Microsoft.App/agents@2026-11-01-preview' = {
  name: agentName
  location: location
  tags: union(tags, { 'hidden-link: /app-insights-resource-id': insights.id })
  identity: { type: 'SystemAssigned, UserAssigned', userAssignedIdentities: { '${identity.id}': {} } }
  properties: {
    knowledgeGraphConfiguration: { identity: identity.id, managedResources: [ resourceGroup().id ] }
    actionConfiguration: { accessLevel: 'Low', mode: 'Review', identity: identity.id }
    incidentManagementConfiguration: { type: 'AzMonitor', connectionName: 'azmonitor' }
    logConfiguration: {
      applicationInsightsConfiguration: {
        appId: insights.properties.AppId
        connectionString: insights.properties.ConnectionString
        applicationInsightsResourceId: insights.id
      }
    }
    defaultModel: { provider: modelProvider, name: 'Automatic' }
    upgradeChannel: 'Preview'
    monthlyAgentUnitLimit: monthlyAgentUnitLimit
    experimentalSettings: { EnableWorkspaceTools: true, EnableHttpTriggers: true, EnableV2AgentLoop: true }
  }
}

// Connectors query with the system-assigned identity, tools with the user-assigned one. Both get the same read roles.
module access 'agent-access.bicep' = [for (principal, i) in [ 'user', 'system' ]: {
  name: 'agent-access-${principal}'
  params: {
    principalId: i == 0 ? identity.properties.principalId : agent.identity.principalId
    // Monitoring Contributor lets the agent acknowledge and close alerts. Only the user-assigned identity gets it.
    groupRoles: concat(map(items(roles), r => r.value), i == 0 ? [ monitoringContributor ] : [])
    aksName: aks.name
    aksRoles: map(items(aksRoles), r => r.value)
  }
}]

resource deployerAdmin 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(agent.id, deployer().objectId, sreAgentAdministrator)
  scope: agent
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', sreAgentAdministrator)
    principalId: deployer().objectId
  }
}

output agentName string = agent.name
output agentId string = agent.id
output endpoint string = agent.properties.agentEndpoint
output identityPrincipalId string = identity.properties.principalId
output portalUrl string = 'https://sre.azure.com/agents${agent.id}'
