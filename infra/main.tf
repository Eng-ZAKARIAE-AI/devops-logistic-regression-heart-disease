terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}
provider "azurerm" {
  features {}
  resource_provider_registrations = "none"
}
variable "location" {
  default = "southafricanorth"
}
variable "ssh_public_key" {
  type = string
}
variable "vm_size" {
  default = "Standard_B2als_v2"
}
resource "azurerm_resource_group" "demo" {
  name     = "rg-heart-demo"
  location = var.location
}
locals {
  group  = azurerm_resource_group.demo.name
  region = azurerm_resource_group.demo.location
}
resource "azurerm_virtual_network" "net" {
  name                = "heart-net"
  location            = local.region
  resource_group_name = local.group
  address_space       = ["10.20.0.0/16"]
}
resource "azurerm_subnet" "app" {
  name                 = "app"
  resource_group_name  = local.group
  virtual_network_name = azurerm_virtual_network.net.name
  address_prefixes     = ["10.20.1.0/24"]
}
resource "azurerm_public_ip" "web" {
  name                = "heart-ip"
  location            = local.region
  resource_group_name = local.group
  allocation_method   = "Static"
  sku                 = "Standard"
}
resource "azurerm_network_security_group" "web" {
  name                = "heart-nsg"
  location            = local.region
  resource_group_name = local.group
  security_rule {
    name                       = "http"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "80"
    source_address_prefix      = "Internet"
    destination_address_prefix = "*"
  }
}
resource "azurerm_network_interface" "nic" {
  name                = "heart-nic"
  location            = local.region
  resource_group_name = local.group
  ip_configuration {
    name                          = "main"
    subnet_id                     = azurerm_subnet.app.id
    private_ip_address_allocation = "Dynamic"
    public_ip_address_id          = azurerm_public_ip.web.id
  }
}
resource "azurerm_network_interface_security_group_association" "web" {
  network_interface_id      = azurerm_network_interface.nic.id
  network_security_group_id = azurerm_network_security_group.web.id
}
resource "azurerm_linux_virtual_machine" "app" {
  name                  = "heart-k3s"
  resource_group_name   = local.group
  location              = local.region
  size                  = var.vm_size
  admin_username        = "azureuser"
  network_interface_ids = [azurerm_network_interface.nic.id]
  depends_on            = [azurerm_network_interface_security_group_association.web]
  admin_ssh_key {
    username   = "azureuser"
    public_key = var.ssh_public_key
  }
  os_disk {
    caching              = "ReadWrite"
    storage_account_type = "StandardSSD_LRS"
    disk_size_gb         = 32
  }
  source_image_reference {
    publisher = "Canonical"
    offer     = "ubuntu-24_04-lts"
    sku       = "server"
    version   = "latest"
  }
  custom_data = base64encode(<<-SCRIPT
    #!/bin/bash
    set -eo pipefail
    curl -sfL https://get.k3s.io | sh -
  SCRIPT
  )
}
output "url" {
  value = "http://${azurerm_public_ip.web.ip_address}"
}
output "scope" {
  value = azurerm_linux_virtual_machine.app.id
}
