/* Selected native static NetworkProcess trust bootstrap. No authority grant. */
#ifndef DUNIT_NETWORK_TRUST_H
#define DUNIT_NETWORK_TRUST_H
#include <gio/gio.h>
#include <libsoup/soup.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    int prepared;
    GTlsDatabase *database;
} DunitNetworkTrust;

/* Zero-initialized, selected authenticated role only. Failure is terminal.
 * Call BEFORE any OpenSSL/TLS/GIO backend initialization in this process. */
int dunit_network_trust_prepare(DunitNetworkTrust *state);
/* Call after genuine built-in g_io_openssl_load(NULL), before any TLS session.
 * The file-backed database is bound to the exact sealed CA path and bytes. */
int dunit_network_trust_install(DunitNetworkTrust *state);
/* Explicitly bind every newly created selected SoupSession to that same DB. */
int dunit_network_trust_attach_session(DunitNetworkTrust *state,SoupSession *session);
/* Borrowed, only after successful installation; never a role identity proof. */
GTlsDatabase *dunit_network_trust_database(DunitNetworkTrust *state);
#ifdef __cplusplus
}
#endif
#endif
