// Demo workload: AKS app, Foundry model, MySQL, Log Analytics, alerts. All names and data are synthetic.
targetScope = 'resourceGroup'

param location string = resourceGroup().location
param nodeSize string = 'Standard_D2s_v5'
param mysqlSku string = 'Standard_B1ms'
param mysqlAdmin string = 'aiopsadmin'
@secure()
param mysqlPassword string
@description('Set to false when MySQL is not available in the subscription or region.')
param deployMySql bool = true
@description('Set to false to skip the Foundry model and the model 429 scenario.')
param deployModel bool = true
param modelName string = 'gpt-5-mini'
param modelVersion string = '2025-08-07'
@description('Thousands of tokens per minute. Kept at the minimum on purpose so that the burst scenario really returns HTTP 429.')
param modelCapacity int = 1
@description('Gives the deployer kubectl access. Set to false when the deployer already has this role on the cluster.')
param assignDeployerAksAdmin bool = true

var suffix = take(uniqueString(resourceGroup().id), 6)
var tags = { purpose: 'aiops-sre-agent-test' }

resource law 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'law-aiops-${suffix}'
  location: location
  tags: tags
  properties: { sku: { name: 'PerGB2018' }, retentionInDays: 30, workspaceCapping: { dailyQuotaGb: 2 } }
}

resource aks 'Microsoft.ContainerService/managedClusters@2024-09-01' = {
  name: 'aks-aiops-${suffix}'
  location: location
  tags: tags
  sku: { name: 'Base', tier: 'Free' }
  identity: { type: 'SystemAssigned' }
  properties: {
    dnsPrefix: 'aiops-${suffix}'
    aadProfile: { managed: true, enableAzureRBAC: true }
    disableLocalAccounts: true
    oidcIssuerProfile: { enabled: true }
    securityProfile: { workloadIdentity: { enabled: true } }
    agentPoolProfiles: [
      { name: 'system', count: 1, vmSize: nodeSize, osType: 'Linux', mode: 'System' }
    ]
    addonProfiles: {
      omsagent: { enabled: true, config: { logAnalyticsWorkspaceResourceID: law.id, useAADAuth: 'true' } }
    }
  }
}

// The cluster accepts only Azure RBAC, and Owner does not include Kubernetes access. Azure Kubernetes Service RBAC Cluster Admin.
resource deployerAksAdmin 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (assignDeployerAksAdmin) {
  name: guid(aks.id, deployer().objectId, 'rbac-cluster-admin')
  scope: aks
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'b1ff04bb-8a4e-4dc4-8eb5-8693973ce19b')
    principalId: deployer().objectId
  }
}

resource dcr 'Microsoft.Insights/dataCollectionRules@2022-06-01' = {
  name: 'MSCI-${location}-aks-aiops-${suffix}'
  location: location
  tags: tags
  kind: 'Linux'
  properties: {
    dataSources: {
      extensions: [
        {
          name: 'ContainerInsightsExtension'
          extensionName: 'ContainerInsights'
          streams: [ 'Microsoft-ContainerLogV2', 'Microsoft-KubeEvents', 'Microsoft-KubePodInventory', 'Microsoft-Perf', 'Microsoft-InsightsMetrics' ]
          extensionSettings: {
            dataCollectionSettings: { interval: '1m', namespaceFilteringMode: 'Off', enableContainerLogV2: true }
          }
        }
      ]
    }
    destinations: { logAnalytics: [ { name: 'law', workspaceResourceId: law.id } ] }
    dataFlows: [
      {
        streams: [ 'Microsoft-ContainerLogV2', 'Microsoft-KubeEvents', 'Microsoft-KubePodInventory', 'Microsoft-Perf', 'Microsoft-InsightsMetrics' ]
        destinations: [ 'law' ]
      }
    ]
  }
}

resource dcra 'Microsoft.Insights/dataCollectionRuleAssociations@2022-06-01' = {
  name: 'ContainerInsightsExtension'
  scope: aks
  properties: { dataCollectionRuleId: dcr.id }
}

resource mysql 'Microsoft.DBforMySQL/flexibleServers@2023-12-30' = if (deployMySql) {
  name: 'mysql-aiops-${suffix}'
  location: location
  tags: tags
  sku: { name: mysqlSku, tier: 'Burstable' }
  properties: {
    version: '8.0.21'
    administratorLogin: mysqlAdmin
    administratorLoginPassword: mysqlPassword
    storage: { storageSizeGB: 20 }
    backup: { backupRetentionDays: 7, geoRedundantBackup: 'Disabled' }
    highAvailability: { mode: 'Disabled' }
    network: { publicNetworkAccess: 'Disabled' }
  }
}

// Leftovers for csp-expert to find: an empty NSG, a disk and a public IP that nothing uses.
resource nsg 'Microsoft.Network/networkSecurityGroups@2024-01-01' = {
  name: 'nsg-aiops-legacy-${suffix}'
  location: location
  tags: tags
  properties: { securityRules: [] }
}

resource idleDisk 'Microsoft.Compute/disks@2024-03-02' = {
  name: 'disk-aiops-unattached-${suffix}'
  location: location
  tags: tags
  sku: { name: 'Standard_LRS' }
  properties: { creationData: { createOption: 'Empty' }, diskSizeGB: 32 }
}

// Idle public IP: a second cost finding for the CSP Expert test.
resource idleIp 'Microsoft.Network/publicIPAddresses@2024-01-01' = {
  name: 'pip-aiops-idle-${suffix}'
  location: location
  tags: tags
  sku: { name: 'Standard' }
  properties: { publicIPAllocationMethod: 'Static' }
}

// ---- Foundry model used by recommend-api (keyless, AKS workload identity) ----
resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' = if (deployModel) {
  name: 'aif-aiops-${suffix}'
  location: location
  tags: tags
  kind: 'AIServices'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  properties: {
    customSubDomainName: 'aif-aiops-${suffix}'
    disableLocalAuth: true
    publicNetworkAccess: 'Enabled'
  }
}

resource model 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = if (deployModel) {
  parent: foundry
  name: 'recommend-model'
  sku: { name: 'GlobalStandard', capacity: modelCapacity }
  properties: { model: { format: 'OpenAI', name: modelName, version: modelVersion } }
}

resource foundryLogs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = if (deployModel) {
  name: 'to-log-analytics'
  scope: foundry
  properties: {
    workspaceId: law.id
    logs: [ { categoryGroup: 'allLogs', enabled: true } ]
    metrics: [ { category: 'AllMetrics', enabled: true } ]
  }
}

resource recommendIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = if (deployModel) {
  name: 'id-recommend-api-${suffix}'
  location: location
  tags: tags
}

resource recommendFederation 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31' = if (deployModel) {
  parent: recommendIdentity
  name: 'aks-shop-recommend-api'
  properties: {
    issuer: aks.properties.oidcIssuerProfile.issuerURL
    subject: 'system:serviceaccount:shop:recommend-api'
    audiences: [ 'api://AzureADTokenExchange' ]
  }
}

// Cognitive Services OpenAI User
resource recommendModelUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (deployModel) {
  name: guid(resourceGroup().id, 'recommend-api', 'openai-user')
  scope: foundry
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd')
    principalId: recommendIdentity!.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource modelAlert 'Microsoft.Insights/metricAlerts@2018-03-01' = if (deployModel) {
  name: 'recommend-model-throttled'
  location: 'global'
  tags: tags
  properties: {
    severity: 2
    enabled: true
    evaluationFrequency: 'PT1M'
    windowSize: 'PT5M'
    scopes: [ foundry.id ]
    autoMitigate: true
    description: 'The model deployment returned more than 20 HTTP 429 responses in the last 5 minutes.'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [
        {
          name: 'throttled'
          criterionType: 'StaticThresholdCriterion'
          metricNamespace: 'Microsoft.CognitiveServices/accounts'
          metricName: 'AzureOpenAIRequests'
          dimensions: [ { name: 'StatusCode', operator: 'Include', values: [ '429' ] } ]
          operator: 'GreaterThan'
          threshold: 20
          timeAggregation: 'Total'
          skipMetricValidation: true
        }
      ]
    }
  }
}

resource oomAlert 'Microsoft.Insights/scheduledQueryRules@2023-03-15-preview' = {
  name: 'shop-pod-oomkilled'
  location: location
  tags: tags
  properties: {
    severity: 2
    enabled: true
    evaluationFrequency: 'PT5M'
    windowSize: 'PT10M'
    scopes: [ law.id ]
    skipQueryValidation: true
    autoMitigate: true
    description: 'A container in the shop namespace was OOMKilled in the last 10 minutes.'
    criteria: {
      allOf: [
        {
          query: 'KubePodInventory | where Namespace == "shop" | where ContainerStatusReason == "OOMKilled" or tostring(ContainerLastStatus) has "OOMKilled" | summarize Pods = dcount(Name)'
          timeAggregation: 'Total'
          metricMeasureColumn: 'Pods'
          operator: 'GreaterThan'
          threshold: 0
          failingPeriods: { numberOfEvaluationPeriods: 1, minFailingPeriodsToAlert: 1 }
        }
      ]
    }
  }
}

resource alert 'Microsoft.Insights/scheduledQueryRules@2023-03-15-preview' = {
  name: 'order-api-http-5xx'
  location: location
  tags: tags
  properties: {
    severity: 1
    enabled: true
    evaluationFrequency: 'PT5M'
    windowSize: 'PT5M'
    scopes: [ law.id ]
    skipQueryValidation: true
    autoMitigate: true
    description: 'order-api returned more than 20 HTTP 5xx responses in the last 5 minutes.'
    criteria: {
      allOf: [
        {
          query: 'ContainerLogV2 | where PodNamespace == "shop" and ContainerName == "order-api" | extend m = parse_json(tostring(LogMessage)) | where toint(m.status) >= 500 | summarize ErrorCount = count()'
          timeAggregation: 'Total'
          metricMeasureColumn: 'ErrorCount'
          operator: 'GreaterThan'
          threshold: 20
          failingPeriods: { numberOfEvaluationPeriods: 1, minFailingPeriodsToAlert: 1 }
        }
      ]
    }
  }
}

output workspaceId string = law.id
output workspaceName string = law.name
output workspaceCustomerId string = law.properties.customerId
output aksName string = aks.name
output aksId string = aks.id
output mysqlName string = deployMySql ? mysql.name : ''
output foundryName string = deployModel ? foundry.name : ''
output modelEndpoint string = deployModel ? 'https://${foundry.name}.openai.azure.com' : ''
output recommendClientId string = deployModel ? recommendIdentity!.properties.clientId : ''
