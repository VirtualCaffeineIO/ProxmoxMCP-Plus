# Public upstream MCP tool coverage

This catalog contains 69 public upstream tools from the v0.7.8 manifest. It is not a disclosure of any deployed server configuration or tool exposure policy.

| Tool | Public upstream description |
|---|---|
| `list_targets` | List configured Proxmox targets without exposing credentials |
| `get_nodes` | List all nodes in the Proxmox cluster |
| `get_node_status` | Get detailed status of a specific node |
| `get_node_time` | Read node clock and timezone for authentication skew diagnostics |
| `get_node_diagnostics` | Read per-node CPU, memory, storage and recent disk/network metrics |
| `get_vms` | List all virtual machines across the cluster |
| `preflight_vm_migration` | Read-only QEMU migration safety assessment |
| `migrate_vm` | Guarded offline QEMU VM migration with local disks |
| `configure_vm_serial_console` | Enable a socket-backed serial console for a stopped VM |
| `import_cloud_image` | Import existing disk image from import-enabled Proxmox storage |
| `get_vm_config` | Get full configuration for a QEMU virtual machine |
| `set_vm_description` | Set/replace the description (Notes field) of a QEMU virtual machine |
| `update_vm_config` | Update sizing, cloud-init, boot media, networking and firmware of an existing QEMU virtual machine |
| `update_vm_resources` | Change CPU cores, memory or balloon target and extend a disk on an existing QEMU virtual machine |
| `get_vm_ip_addresses` | Get a running VM's network interfaces and IP addresses via the QEMU guest agent |
| `get_next_vmid` | Get the next free VM/container ID in the cluster |
| `create_vm` | Create a new virtual machine with specified resources and optional UEFI, Secure Boot keys and TPM 2.0 |
| `clone_vm` | Clone an existing virtual machine |
| `execute_vm_command` | Execute a shell command in a VM using QEMU Guest Agent or configured Linux guest SSH |
| `start_vm` | Start a virtual machine |
| `stop_vm` | Force stop a virtual machine |
| `shutdown_vm` | Gracefully shutdown a virtual machine |
| `reset_vm` | Reset (restart) a virtual machine |
| `delete_vm` | Completely delete a virtual machine |
| `get_storage` | List available storage pools |
| `get_node_storage` | Read node-specific capacity, status and content capability of storage pools |
| `get_cluster_status` | Get overall cluster status and health |
| `get_cluster_join_info` | Read cluster join information and certificate fingerprint with credential redaction |
| `list_jobs` | List persistent Proxmox task jobs |
| `get_job` | Get a persistent job by ID |
| `poll_job` | Poll a Proxmox task job for current status |
| `cancel_job` | Request cancellation for a Proxmox task job |
| `retry_job` | Retry an eligible failed or cancelled job |
| `get_containers` | List all LXC containers |
| `preflight_container_migration` | Read-only, fail-closed preflight checks for LXC migration |
| `start_container` | Start LXC containers |
| `stop_container` | Stop LXC containers |
| `restart_container` | Restart LXC containers |
| `update_container_resources` | Update CPU/Memory/Disk for an LXC container |
| `create_container` | Create a new LXC container |
| `delete_container` | Delete LXC containers |
| `migrate_container` | Submit an explicitly confirmed LXC migration and track its task |
| `execute_container_command` | Execute a shell command inside an LXC container via SSH |
| `execute_node_command` | Execute an authorized shell command on a Proxmox node via SSH |
| `update_container_ssh_keys` | Update root authorized_keys inside an LXC container |
| `get_container_config` | Get full configuration for an LXC container |
| `set_container_description` | Set/replace the description (Notes field) of an LXC container |
| `get_container_ip` | Get current IP address information for an LXC container |
| `list_snapshots` | List all snapshots for a VM or container |
| `create_snapshot` | Create a new snapshot |
| `delete_snapshot` | Delete a specific snapshot |
| `rollback_snapshot` | Rollback to a specific snapshot |
| `list_isos` | List available ISO images |
| `list_templates` | List available LXC templates |
| `download_iso` | Download an ISO image |
| `download_template` | Download an LXC template archive to Proxmox storage |
| `delete_iso` | Delete an ISO or template |
| `list_backups` | List available backups |
| `create_backup` | Create a backup of a VM or container |
| `restore_backup` | Restore from a backup |
| `delete_backup` | Delete a specific backup |
| `get_node_syslog` | Read syslog entries from a Proxmox node |
| `get_task_log` | Get the log output of a specific Proxmox task by its UPID |
| `get_cluster_log` | Read recent cluster-wide log entries |
| `get_node_firewall_log` | Read the host firewall log of a Proxmox node |
| `get_guest_firewall_log` | Read the firewall log of a VM (qemu) or container (lxc) |
| `update_container_network` | Update an existing LXC network interface, preserving unspecified NIC settings. |
| `list_bridges` | List Linux/OVS bridges and permitted SDN VNets on a selected node. |
| `reconcile_job` | Reconcile an uncertain retry with a verified task UPID or explicit confirmation that no task was submitted. |

Conditional tools remain controlled by existing configuration. The candidate adds seven read-only tools. Production exposure and permission checks require a separately authorized deployment; general host shell remains disabled.
