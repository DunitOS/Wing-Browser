#ifndef WING_VERIFY_CHAIN_H
#define WING_VERIFY_CHAIN_H
#include <gio/gio.h>
static int verify_test_chain(GTlsDatabase *db,const char *path,const char *name,GTlsCertificateFlags *flags)
{
    GError *error=NULL;GTlsCertificate *cert=g_tls_certificate_new_from_file(path,&error);
    if(!cert||error){g_clear_error(&error);g_clear_object(&cert);return 0;}
    GSocketConnectable *identity=g_network_address_new(name,443);
    *flags=g_tls_database_verify_chain(db,cert,G_TLS_DATABASE_PURPOSE_AUTHENTICATE_SERVER,
        identity,NULL,G_TLS_DATABASE_VERIFY_NONE,NULL,&error);
    int ok=!error;
    g_clear_error(&error);g_object_unref(identity);g_object_unref(cert);return ok;
}
#endif
